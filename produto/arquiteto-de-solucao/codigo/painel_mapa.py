# ---------------------------------------------------------------- mapa AS-IS

MEDIDAS = (('execucao', 'execução', 'esforco'), ('espera', 'espera', None), ('volume', 'volume', 'volume'))
BASES = {'medida': 'medido', 'estimada': 'estimado', 'nao_sei': 'nao_sabemos'}


def critica_do_mapa(etapa):
    """A mesma regra do Mapeador: "sim" só com o nome de quem confirmou; dor de impacto alto já sugere."""
    valor = etapa.get('critica')
    valor = 'sim' if valor is True else 'nao' if valor is False else slug(valor)
    if valor in ('sim', 'nao') and etapa.get('critica_quem'):
        return '' if valor == 'nao' else 'sim'
    alta = any(isinstance(d, dict) and slug(d.get('impacto')) == 'alto' for d in lista(etapa.get('dores')))
    return 'sugerida' if valor in ('sim', 'sugerida') or alta else ''


def medidas_do_mapa(etapa):
    """Execução, espera e volume num texto só, com a base de cada número. Mapas antigos têm só o texto."""
    medidas, saida = etapa.get('medidas') if isinstance(etapa.get('medidas'), dict) else {}, []
    for chave, rotulo, antigo in MEDIDAS:
        medida = medidas.get(chave) or (etapa.get(antigo) if antigo else None)
        medida = medida if isinstance(medida, dict) else {'valor': medida}
        base = BASES.get(slug(medida.get('base')), slug(medida.get('base')))
        valor = '' if medida.get('valor') is None else str(medida['valor']).strip()
        if base == 'nao_sabemos':
            saida.append(f'{rotulo}: não sabemos')
        elif valor:
            saida.append(f"{rotulo}: {valor}{f' ({base})' if base in ('medido', 'estimado') else ''}")
    return ' · '.join(saida)


def aceites_do_mapa(mapa):
    """(aceites que valem, aceites que caíram). O Mapeador marca com "mudou" o que caiu porque o processo mudou."""
    vale, caiu = [], []
    for aceite in lista(mapa.get('aceites')):
        if isinstance(aceite, dict):
            partes = [aceite.get('quem'), aceite.get('versao') and f"v{aceite['versao']}", aceite.get('data'),
                      aceite.get('ressalvas') and f"com ressalvas: {curto(aceite['ressalvas'], 160)}"]
            (caiu if aceite.get('mudou') else vale).append(' · '.join(str(p) for p in partes if p))
    return vale, caiu


def perguntas_que_bloqueiam(mapa):
    """[{texto, dono}] das perguntas sem resposta que seguram o mapa. O dono é o papel, não o nome da pessoa."""
    papeis = {p['id']: p.get('nome') for p in lista(mapa.get('personas')) if p.get('id')}
    for pessoa in lista(mapa.get('pessoas')):
        if isinstance(pessoa, dict) and pessoa.get('id') and pessoa['id'] not in papeis:
            papeis[pessoa['id']] = papeis.get(pessoa.get('persona')) or pessoa.get('cargo')
    saida = []
    for grupo in lista(mapa.get('perguntas')):
        for item in lista(grupo.get('itens')):
            if isinstance(item, dict) and item.get('bloqueia') and not str(item.get('resposta') or '').strip():
                donos = [papeis.get(q) for q in lista(item.get('quem') or grupo.get('quem')) if isinstance(q, str)]
                saida.append({'texto': item['texto'], 'dono': ' e '.join(d for d in donos if d) or 'Negócio (AS-IS)'})
    return saida


def resumir_mapa(mapa):
    """Recorte do mapa do Mapeador: só o que o painel compara com a solução."""
    meta = mapa['meta']
    personas = {p['id']: p.get('nome') or p['id'] for p in lista(mapa.get('personas'))}
    sistemas = {s['id']: s.get('nome') or s['id'] for s in lista(mapa.get('sistemas'))}
    fluxos = []
    for fluxo in lista(mapa.get('fluxos')):
        raias = lista(fluxo.get('raias')) or ['Responsável']
        etapas = []
        for posicao, etapa in enumerate(lista(fluxo.get('etapas'))):
            if etapa.get('status') in ('gap', 'fut'):
                continue
            raia = etapa.get('raia')
            if isinstance(raia, int):
                raia = raias[raia] if 0 <= raia < len(raias) else raias[0]
            etapas.append({
                'id': str(etapa.get('id')), 'titulo': etapa.get('titulo') or '', 'col': etapa.get('col', posicao),
                'papel': personas.get(raia) or sistemas.get(raia) or str(raia or raias[0]),
                'sistemas': [sistemas.get(s, s) for s in lista(etapa.get('sistemas') or etapa.get('sistema'))],
                'frequencia': etapa.get('frequencia') or '', 'descricao': etapa.get('descricao') or '',
                'dores': len(lista(etapa.get('dores'))), 'confirmada': etapa.get('status') == 'ok',
                'critica': critica_do_mapa(etapa), 'medidas': medidas_do_mapa(etapa)})
        fluxos.append({'id': str(fluxo.get('id')), 'nome': fluxo.get('nome') or '', 'cor': fluxo.get('cor') or '#00A6A6',
                       'etapas': etapas})
    return {'projeto': meta['projeto'], 'versao': meta.get('versao'), 'revisao': meta.get('revisao'),
            'aceites': aceites_do_mapa(mapa)[0], 'bloqueios': [p['texto'] for p in perguntas_que_bloqueiam(mapa)],
            'fluxos': fluxos}


def registros_do_mapa(mapa):
    """Dores, bases, regras e usuários do AS-IS viram registros, para nada depender de cópia manual."""
    fonte = f"AS-IS v{mapa['meta'].get('versao') or 1}"
    personas = {p['id']: p.get('nome') or p['id'] for p in lista(mapa.get('personas'))}
    usados, saida = set(), []

    def dor(bruta, papel, etapa=None):
        bruta = bruta if isinstance(bruta, dict) else {'texto': bruta}
        if not bruta.get('texto'):
            return
        item = {'id': novo_id('DOR', usados), 'texto': bruta['texto'], 'fonte': fonte, 'estado': 'pendente',
                'vinculos': [], 'papel': papel, 'causa': bruta.get('causa'), 'quanto': bruta.get('quanto')}
        if slug(bruta.get('impacto')) in NIVEL:
            item['impacto'] = slug(bruta['impacto'])
        if etapa:
            item.update(asis=[str(etapa.get('id'))], frequencia=etapa.get('frequencia'))
        saida.append({c: v for c, v in item.items() if v not in (None, '')})

    for fluxo in lista(mapa.get('fluxos')):
        for etapa in lista(fluxo.get('etapas')):
            if etapa.get('status') not in ('gap', 'fut'):
                for bruta in lista(etapa.get('dores')):
                    dor(bruta, personas.get(etapa.get('raia'), str(etapa.get('raia') or '')), etapa)
    for pessoa in lista(mapa.get('personas')):
        for bruta in lista(pessoa.get('dores')):
            dor(bruta, pessoa.get('nome'))
        saida.append({'id': novo_id('PER', usados), 'papel': pessoa.get('nome'), 'fonte': fonte, 'estado': 'pendente',
                      'vinculos': [], 'hoje': pessoa.get('descricao') or '', 'quantos': pessoa.get('quantidade') or ''})
    for base in lista(mapa.get('sistemas')):
        for bruta in lista(base.get('dores')):
            dor(bruta, base.get('nome'))
        rotulo = f"{base.get('tipo') or ''} {base.get('nome') or ''}"
        saida.append({'id': novo_id('D', usados), 'titulo': base.get('nome'), 'texto': base.get('descricao') or '',
                      'fonte': fonte, 'estado': 'pendente', 'vinculos': [], 'tipo': base.get('tipo') or '',
                      'manual': bool(re.search(r'planilha|excel|manual|e-?mail|papel', rotulo, re.I)),
                      'dono': base.get('dono') or '', 'atualizacao': base.get('atualizacao') or '',
                      'campos': lista(base.get('dados')), 'onde': base.get('local') or base.get('tipo') or ''})
    for regra in lista(mapa.get('regras')):
        saida.append({'id': novo_id('RN', usados), 'titulo': regra.get('titulo'), 'fonte': fonte, 'estado': 'pendente',
                      'vinculos': [], 'hoje': regra.get('descricao') or '', 'formula': regra.get('formula') or '',
                      'dono': regra.get('dono') or ''})
    return saida
