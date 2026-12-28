# ---------------------------------------------------------------- conferência

def ligacoes(dados):
    vizinhos = {r['id']: set() for r in dados['registros']}
    for item in dados['registros']:
        for ref in item['vinculos']:
            if ref in vizinhos:
                vizinhos[item['id']].add(ref)
                vizinhos[ref].add(item['id'])
    return lambda chave, classe: sorted(v for v in vizinhos.get(chave, ()) if tipo(v) == classe)


def conferir_beneficios(beneficios):
    """Total de cinco anos só com base única, unidade, fonte, confirmação e cinco números."""
    bases = Counter(slug(b.get('base')) for b in beneficios)
    totais, avisos = {}, []
    for item in beneficios:
        base, anos = slug(item.get('base')), item.get('anos')
        numeros = isinstance(anos, list) and len(anos) == 5 and all(
            type(v) in (int, float) and math.isfinite(v) for v in anos)
        if not base or bases[base] > 1:
            avisos.append((item['id'], 'total suspenso: base ausente ou repetida em outro benefício'))
        elif not numeros:
            avisos.append((item['id'], 'faltam os cinco valores anuais'))
        elif not (item.get('unidade') and item.get('fonte') and item.get('estado') == 'confirmado'):
            avisos.append((item['id'], 'sem total até confirmar unidade, fonte e valores'))
        else:
            soma = f'{sum(Decimal(str(v)) for v in anos):f}'
            totais[item['id']] = f"{soma.rstrip('0').rstrip('.') if '.' in soma else soma} {item['unidade']}"
    return totais, avisos


def conferir(dados):
    """Lacunas por aba. A ausência de uma etapa que ainda não começou não vira lacuna."""
    por_tipo = {}
    for item in dados['registros']:
        por_tipo.setdefault(tipo(item['id']), []).append(item)
    de = lambda classe: por_tipo.get(classe, [])
    indice = {r['id']: r for r in dados['registros']}
    lig = ligacoes(dados)
    faltas = {aba: [] for aba, _ in ABAS}

    def exigir(aba, item, campos):
        vazios = [rotulo for campo, rotulo in campos if item.get(campo) in (None, '', [])]
        if vazios:
            faltas[aba].append((item['id'], 'falta ' + ', '.join(vazios)))

    for item in de('DOR'):
        campos = [('impacto', 'impacto'), ('onda', 'resultado da priorização'), ('racional', 'racional')]
        if item.get('onda') == 'agora':
            campos += [('beneficio', 'benefício esperado'), ('ordem', 'ordem')]
            if not lig(item['id'], 'OBJ'):
                faltas['dores'].append((item['id'], 'dor priorizada sem objetivo'))
        exigir('dores', item, campos)
    if de('BM') or de('ALT'):
        for frente in ('mercado', 'global'):
            if not any(b.get('tipo') == frente for b in de('BM')):
                faltas['alternativas'].append(('', f'referência {frente}: não consultada nem dispensada'))
        for item in de('BM'):
            if item.get('status') in (None, 'pendente', 'nao_consultado'):
                faltas['alternativas'].append((item['id'], 'referência ainda sem evidência'))
        if len(de('ALT')) < 2:
            faltas['alternativas'].append(('', 'compare ao menos duas alternativas, incluindo não investir'))
        if not any(a.get('decisao') == 'escolhida' for a in de('ALT')):
            faltas['alternativas'].append(('', 'nenhuma alternativa escolhida pelo negócio'))
    ativos = [r for r in de('RF') if r.get('moscow') != 'wont']
    for item in de('OBJ'):
        exigir('requisitos', item, [('indicador', 'indicador'), ('hoje', 'valor atual'), ('meta', 'meta')])
    for item in de('RF'):
        exigir('requisitos', item, [('moscow', 'MoSCoW'), ('racional', 'racional da prioridade')])
        dores = [indice[d] for d in lig(item['id'], 'DOR')]
        if not dores:
            faltas['requisitos'].append((item['id'], 'sem dor vinculada'))
        elif item.get('moscow') == 'must' and all(d.get('onda') in ('depois', 'fora') for d in dores):
            faltas['requisitos'].append((item['id'], 'Must ligado só a dores que não foram priorizadas agora'))
        if item in ativos and not lig(item['id'], 'CA'):
            faltas['requisitos'].append((item['id'], 'sem critério de aceite'))
    if de('RF'):
        for item in de('DOR'):
            if item.get('onda') == 'agora' and not lig(item['id'], 'RF'):
                faltas['requisitos'].append((item['id'], 'dor priorizada sem requisito'))
        if not de('RNF'):
            faltas['requisitos'].append(('', 'nenhum requisito não funcional'))
    for item in de('RNF'):
        exigir('requisitos', item, [('moscow', 'MoSCoW'), ('verificar', 'como verificar')])
    for item in de('CA'):
        exigir('requisitos', item, [('dado', 'dado'), ('quando', 'quando'), ('entao', 'então')])
        if not lig(item['id'], 'RF') and not lig(item['id'], 'RNF'):
            faltas['requisitos'].append((item['id'], 'critério sem requisito'))
    for item in de('TB'):
        exigir('jornada', item, [('papel', 'papel'), ('mudanca', 'tipo de mudança')])
        if dados.get('asis') and item.get('mudanca') not in (None, 'nova') and not item.get('asis'):
            faltas['jornada'].append((item['id'], 'sem a atividade AS-IS que substitui'))
    if de('TB'):
        papeis = {slug(p.get(c)) for p in de('PER') for c in ('papel', 'titulo')} | {'solucao', 'sistema'}
        for papel in sorted({t['papel'] for t in de('TB') if t.get('papel') and t.get('mudanca') != 'automatizada'
                             and slug(t['papel']) not in papeis}):
            faltas['jornada'].append(('', f'impacto em "{papel}" não descrito'))
        for item in de('PER'):
            exigir('jornada', item, [('depois', 'como fica depois'), ('impacto', 'grau do impacto')])
    for item in de('D'):
        exigir('dados', item, [('onde', 'onde está'), ('dono', 'dono'), ('precisa', 'o que a solução precisa'),
                               ('tratamento', 'tratamento')])
        if item.get('manual') and not item.get('destino'):
            faltas['dados'].append((item['id'], 'base manual sem destino'))
    for item in de('RN'):
        exigir('dados', item, [('tratamento', 'manter, alterar, nova ou aposentar'), ('dono', 'dono')])
    entregas = sorted(de('R'), key=lambda r: r['id'])
    if entregas:
        principais = [r['id'] for r in entregas if r.get('tipo') != 'poc']
        for item in entregas:
            exigir('entregas', item, [('objetivo', 'objetivo'), ('testar', 'como testar'), ('sucesso', 'critério de sucesso'),
                                      ('avancar', 'sinal para avançar')])
        for item in ativos:
            destinos = [r for r in lig(item['id'], 'R') if r in principais]
            if len(destinos) != 1:
                faltas['entregas'].append((item['id'], 'sem entrega definida' if not destinos else 'em mais de uma entrega'))
            elif item.get('moscow') == 'must' and destinos[0] != principais[0]:
                faltas['entregas'].append((item['id'], f'Must fora da {principais[0]}'))
        if not any(r.get('tipo') == 'poc' for r in entregas):
            faltas['entregas'].append(('', 'nenhuma POC: confirme se dá para testar a hipótese em menor escala'))
        if not de('BEN'):
            faltas['entregas'].append(('', 'nenhum benefício estimado'))
    totais, avisos = conferir_beneficios(de('BEN'))
    faltas['entregas'] += avisos
    tem_prototipo = bool(dados['prototipo'].get('arquivo'))
    if tem_prototipo or de('PT'):
        if not tem_prototipo:
            faltas['prototipo'].append(('', 'protótipo ainda não anexado ao painel'))
        for item in ativos:
            if item.get('moscow') == 'must' and not any(lig(c, 'PT') for c in lig(item['id'], 'CA')):
                faltas['prototipo'].append((item['id'], 'Must sem cenário de demonstração'))
        for item in de('PT'):
            if item.get('negocio') != 'aprovado':
                faltas['prototipo'].append((item['id'], 'sem aceite do negócio'))
    tem = {'dores': any(d.get('onda') for d in de('DOR')), 'alternativas': de('ALT') or de('BM'),
           'requisitos': de('RF') or de('OBJ'), 'jornada': de('TB'), 'entregas': entregas,
           'dados': any(x.get('tratamento') for x in de('D') + de('RN')), 'prototipo': tem_prototipo or de('PT')}
    abas = {aba: {'nome': nome, 'situacao': 'a_iniciar' if not tem[aba] else 'andamento' if faltas[aba] else 'completo',
                  'faltas': [{'id': i, 'texto': t} for i, t in faltas[aba]] if tem[aba] else []} for aba, nome in ABAS}
    return abas, totais
