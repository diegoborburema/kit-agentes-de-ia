# ---------------------------------------------------------------- ações

def relatorio(abas, totais, limite=6):
    linhas = []
    for aba in abas.values():
        rotulo = {'a_iniciar': 'a iniciar', 'andamento': f"{len(aba['faltas'])} lacuna(s)", 'completo': 'completa'}[aba['situacao']]
        linhas.append(f"{aba['nome']}: {rotulo}")
        linhas += [f"  - {f['id'] + ': ' if f['id'] else ''}{f['texto']}" for f in aba['faltas'][:limite]]
        if len(aba['faltas']) > limite:
            linhas.append(f"  - e mais {len(aba['faltas']) - limite}")
    return linhas + [f'Total em 5 anos {chave}: {total}' for chave, total in totais.items()]


def concluir(pasta, dados, prototipo, resumo, mudou):
    destino, _, abas, totais = gravar(pasta, dados, prototipo, resumo)
    return '\n'.join([f'GRAVADO: {destino}', 'Mudanças: ' + ('; '.join(mudou[:40]) or 'nenhuma nos registros'), ''] +
                     relatorio(abas, totais) + ['', entregar(destino)])


def dores_fora(dados, mapa):
    """Dores do mapa que o painel não tem, nem no histórico (unidas a outra ou retiradas)."""
    textos = {slug(r.get('texto')) for r in dados['registros'] if tipo(r['id']) == 'DOR'}
    historico = '|'.join(slug(h.get('texto')) for h in dados['historico'])
    return [r['texto'] for r in registros_do_mapa(mapa) if tipo(r['id']) == 'DOR'
            and slug(r['texto']) not in textos and slug(curto(r['texto']).rstrip('…')) not in historico]


def importar_mapa(dados, lido):
    mapa, avisos = lido['mapa'], []
    dados['asis'] = resumir_mapa(mapa)
    existentes = {tipo(r['id']) for r in dados['registros']}
    novos = [r for r in registros_do_mapa(mapa) if tipo(r['id']) not in existentes]
    if 'DOR' in existentes:
        avisos += [f'AVISO: dor do AS-IS que não está no painel: "{curto(t)}". Se for nova, inclua com id novo' for t in dores_fora(dados, mapa)]
    dados['registros'] += novos
    contagem = Counter(tipo(r['id']) for r in novos)
    avisos.append(f"AS-IS {mapa['meta']['projeto']} v{mapa['meta'].get('versao')} importado: " +
                  (', '.join(f'{n} {c}' for c, n in contagem.items()) or 'só o fluxo, os registros já existiam'))
    usados = {p['id'] for p in dados['pendencias']}
    textos = {slug(p['texto']) for p in dados['pendencias']}
    for pergunta in perguntas_que_bloqueiam(mapa):
        if slug(pergunta['texto']) not in textos:
            dados['pendencias'].append({'id': novo_id('Q', usados), **pergunta, 'bloqueia': True})
    avisos += [f'AVISO: o aceite do AS-IS por {a} deixou de valer, porque o processo mudou depois' for a in aceites_do_mapa(mapa)[1]]
    return avisos


def acao_novo(pasta, pedido):
    mapa = escolher(pasta, pedido, 'mapa')
    projeto = pedido.get('projeto') or (mapa and mapa['mapa']['meta']['projeto'])
    if not projeto:
        raise Falha('informe "projeto" ou anexe o mapa AS-IS')
    if any('painel' in a and slug(a['painel']['meta']['projeto']) == slug(projeto) for a in listar(pasta)):
        raise Falha(f'já existe um painel de {projeto} nesta conversa; use "atualizar"')
    dados = vazio(projeto)
    avisos = importar_mapa(dados, mapa) if mapa else [
        f'AVISO: "{nome}" chegou incompleto ao interpretador; peça para abrir o AS-IS dentro do painel, em Abrir arquivo'
        for onde in pastas_de_leitura(pasta) for nome in sorted(os.listdir(onde))
        if nome.lower().endswith(('.html', '.htm')) and os.path.getsize(os.path.join(onde, nome)) < 1000]
    return aplicar_e_gravar(pasta, pedido, dados, None, avisos, 'Primeira versão do painel', True)


def acao_atualizar(pasta, pedido):
    base = escolher(pasta, pedido, 'painel')
    if not base:
        raise Falha('não há painel nesta conversa; peça o mais recente ou use "novo"')
    dados, avisos = copy.deepcopy(base['painel']), []
    if base.get('migrado'):
        avisos.append('dossiê da versão anterior convertido para o painel')
    if pedido.get('mapa'):
        avisos += importar_mapa(dados, escolher(pasta, pedido, 'mapa'))
    return aplicar_e_gravar(pasta, pedido, dados, base['prototipo'], avisos, 'Atualização')


def aplicar_e_gravar(pasta, pedido, dados, prototipo, avisos, padrao, inicial=False):
    novo, erros, mudou, alertas = aplicar(dados, bloco_de(pedido), inicial)
    if erros:
        return f'NÃO GRAVADO: {len(erros)} problema(s). Corrija o bloco e rode de novo.\n' + '\n'.join('  ERRO ' + e for e in erros[:25])
    saida = concluir(pasta, novo, prototipo, pedido.get('resumo') or padrao, avisos + mudou)
    return saida + ('\n\nCorrija na próxima gravação:\n' + '\n'.join('  AVISO ' + a for a in alertas[:25]) if alertas else '')


def detalhe_da_atividade(etapa):
    marca = {'sim': 'CRÍTICA', 'sugerida': 'crítica sugerida'}.get(etapa.get('critica'))
    return ''.join(' · ' + p for p in (marca, etapa.get('medidas')) if p)


def acao_ler(pasta, pedido):
    base = escolher(pasta, pedido, 'painel')
    if not base:
        mapas = [os.path.basename(a['arquivo']) for a in listar(pasta) if 'mapa' in a]
        return 'Não há painel nesta conversa.' + (f' Mapa AS-IS encontrado: {", ".join(mapas)}. Use "novo".' if mapas else '')
    dados = base['painel']
    abas, totais = conferir(dados)
    linhas = [f"PAINEL: {dados['meta']['projeto']} r{numero(dados['meta'].get('revisao')):02d} ({os.path.basename(base['arquivo'])})"]
    linhas += relatorio(abas, totais, 12) + ['', 'Registros:']
    linhas += [f"  {r['id']} [{r.get('onda') or r.get('moscow') or r.get('mudanca') or r['estado']}] {curto(nome_de(r))}"
               f"{' → ' + ', '.join(r['vinculos']) if r['vinculos'] else ''}" for r in dados['registros']]
    linhas += ['', 'Pendências:'] + [f"  {p['id']}{' BLOQUEIA' if p.get('bloqueia') else ''} {p.get('dono')}: {curto(p['texto'], 160)}"
                                     for p in dados['pendencias'] if not p.get('resposta')]
    if dados['asis']:
        linhas += ['', 'Aceite do AS-IS: ' + ('; '.join(dados['asis']['aceites']) or 'nenhum que valha hoje'), 'Atividades AS-IS:']
        linhas += [f"  {e['id']} {e['papel']}: {curto(e['titulo'])}{detalhe_da_atividade(e)}" for f in dados['asis']['fluxos'] for e in f['etapas']]
    texto, parte = '\n'.join(linhas), max(1, numero(pedido.get('parte')) or 1)
    total = max(1, math.ceil(len(texto) / LIMITE_SAIDA))
    parte = min(parte, total)
    trecho = texto[(parte - 1) * LIMITE_SAIDA:parte * LIMITE_SAIDA]
    return trecho + (f'\n(parte {parte} de {total}; peça "parte": {parte + 1})' if parte < total else '')


def acao_ver(pasta, pedido):
    base = escolher(pasta, pedido, 'painel')
    if not base:
        raise Falha('não há painel nesta conversa')
    itens = set(lista(pedido.get('itens')))
    achados = [r for r in base['painel']['registros'] if r['id'] in itens or tipo(r['id']) in itens]
    return json.dumps(achados, ensure_ascii=False, indent=1)[:LIMITE_SAIDA * 2]


def acao_prompt(pasta, pedido):
    base = escolher(pasta, pedido, 'painel')
    texto = gerar_prompt(base['painel']) if base else ''
    if not texto:
        raise Falha('o prompt sai dos requisitos: registre ao menos um RF antes')
    destino = os.path.join(pasta, f"Prompt do protótipo {nome_seguro(base['painel']['meta']['projeto'])}.txt")
    with open(destino, 'w', encoding='utf-8', newline='\n') as arquivo:
        arquivo.write(texto)
    return f'GRAVADO: {destino}\nO mesmo texto está na aba Protótipo, com botão de copiar.\n{entregar(destino)}'


def acao_prototipo(pasta, pedido):
    base = escolher(pasta, pedido, 'painel')
    if not base:
        raise Falha('não há painel nesta conversa; crie um com "novo" antes do protótipo')
    if not pedido.get('arquivo'):
        raise Falha('informe "arquivo": o .js escrito com o kit ou um protótipo .html pronto')
    origem = achar(pasta, pedido['arquivo'])
    with open(origem, encoding='utf-8-sig') as arquivo:
        codigo = arquivo.read()
    dados, avisos = copy.deepcopy(base['painel']), []
    if origem.lower().endswith('.js'):
        if 'App(' not in codigo:
            raise Falha('o arquivo .js precisa chamar App({...}), como descrito na skill solucao-prototipo')
        if len(re.findall(r'\brender\b', codigo)) < 3:
            avisos.append('AVISO: menos de três abas; confira se a jornada inteira está coberta')
        html = achar_asset(KIT).replace('/*APP*/', re.sub(r'</(script)', r'<\\/\1', codigo, flags=re.I))
    else:
        html = codigo
    if re.search(r'(?:src|href)\s*=\s*["\'](?:https?:)?//|\bfetch\s*\(|XMLHttpRequest', html, re.I):
        avisos.append('AVISO: o protótipo busca algo na internet; ele precisa funcionar sozinho')
    if re.search(r'id="(solucao|map)-data"', html):
        raise Falha('este arquivo é um painel ou um mapa, não um protótipo')
    ausentes = [r['id'] for r in dados['registros'] if tipo(r['id']) == 'RF' and r.get('moscow') in ('must', 'should') and r['id'] not in codigo]
    if ausentes:
        avisos.append('AVISO: requisitos não citados no protótipo: ' + ', '.join(ausentes))
    versao = numero(dados['prototipo'].get('versao')) + 1
    nome = f"Protótipo {nome_seguro(dados['meta']['projeto'])} p{versao:02d}.html"
    with open(os.path.join(pasta, nome), 'w', encoding='utf-8', newline='\n') as arquivo:
        arquivo.write(html)
    dados['prototipo'] = {'arquivo': nome, 'versao': f'p{versao:02d}', 'origem': pedido.get('origem') or 'agente', 'nao_citados': ausentes}
    novo, erros, mudou, alertas = aplicar(dados, bloco_de(pedido))
    avisos += ['AVISO: ' + a for a in alertas]
    if erros:
        return 'NÃO GRAVADO no painel:\n' + '\n'.join('  ERRO ' + e for e in erros)
    return '\n'.join(avisos + [concluir(pasta, novo, html, pedido.get('resumo') or f'Protótipo p{versao:02d}', mudou),
                               f'O protótipo também está separado em: {os.path.join(pasta, nome)}'])


EXEMPLO, NOME_EXEMPLO = 'exemplo-painel.json', 'Exemplo de painel da solução.html'


def acao_exemplo(pasta, pedido):
    dados = json.loads(achar_asset(EXEMPLO))
    destino = os.path.join(pasta, NOME_EXEMPLO)
    with open(destino, 'w', encoding='utf-8', newline='\n') as arquivo:
        arquivo.write(embutir(achar_asset(MODELO), dados['painel'], dados['prototipo']))
    return f'GRAVADO: {destino} (projeto fictício)\n{entregar(destino)}'


ACOES = {'novo': acao_novo, 'ler': acao_ler, 'ver': acao_ver, 'atualizar': acao_atualizar,
         'prototipo': acao_prototipo, 'prompt': acao_prompt, 'exemplo': acao_exemplo}


def executar(pedido, pasta=None):
    """Ponto único de entrada: recebe o pedido (dict ou texto JSON) e devolve o relatório em texto."""
    if isinstance(pedido, str):
        try:
            pedido = json.loads(pedido, strict=False)
        except json.JSONDecodeError as erro:
            return (f'PEDIDO INVÁLIDO: JSON quebrado perto de «{pedido[max(0, erro.pos - 40):erro.pos + 20]}» ({erro.msg}). Chaves e '
                    'textos entre aspas duplas; aspas duplas dentro de um texto viram \\"; apóstrofo no texto: use ’ ou \\u0027.')
    if not isinstance(pedido, dict) or pedido.get('acao') not in ACOES:
        return f'PEDIDO INVÁLIDO: "acao" é uma destas: {", ".join(ACOES)}.'
    try:
        return ACOES[pedido['acao']](pasta or pasta_de_trabalho(), pedido)
    except Falha as erro:
        return f'ERRO (nada foi gravado): {erro}.'
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as erro:
        return f'ERRO (nada foi gravado): formato não reconhecido ({type(erro).__name__}: {erro}).'


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 2:
        print('PEDIDO INVÁLIDO: ' + (f'o pedido chegou partido em {len(sys.argv) - 1} pedaços' if len(sys.argv) > 2 else 'sem pedido') +
              '. Ponha o JSON inteiro entre aspas simples, num argumento só: \'{"acao": "ler"}\'')
        sys.exit(1)
    entrada = sys.argv[1]
    if entrada.lower().endswith('.json') and os.path.isfile(entrada):
        with open(entrada, encoding='utf-8-sig') as arquivo_pedido:
            entrada = arquivo_pedido.read()
    saida = executar(entrada)
    print(saida)
    sys.exit(0 if not re.match(r'(NÃO GRAVADO|ERRO|PEDIDO INVÁLIDO)', saida) else 1)
