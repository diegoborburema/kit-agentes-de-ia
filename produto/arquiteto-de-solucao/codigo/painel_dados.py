# ---------------------------------------------------------------- dados: ler, migrar e aplicar

def migrar(velho):
    """Dossiê das versões 0.1 a 0.3 (solucao-1) no formato do painel."""
    registros, posicao = [], 0
    for bruto in lista(velho.get('registros')):
        if not RE_ID.fullmatch(str(bruto.get('id'))):
            continue
        classe = tipo(bruto['id'])
        item, outros = {}, {}
        detalhes = bruto.get('detalhes') if isinstance(bruto.get('detalhes'), dict) else {}
        for chave, valor in {**detalhes, **{c: v for c, v in bruto.items() if c != 'detalhes'}}.items():
            nome = chave if chave in CAMPOS[classe] else APELIDOS.get(chave, chave)
            aceitos = aceitos_em(classe, nome)
            if nome == 'estado':
                item[nome] = next((e for e in ('confirmado', 'hipotese') if slug(valor) == e or
                                   (e == 'hipotese' and slug(valor).startswith(e))), 'pendente')
                if slug(valor) != item[nome]:
                    outros['estado original'] = valor
            elif nome not in CAMPOS[classe] or (aceitos and opcao(valor) not in aceitos):
                if chave != 'release':
                    outros[chave] = valor
            else:
                item[nome] = opcao(valor) if aceitos else valor
        if classe == 'TB' and 'ordem' not in item:
            posicao += 1
            item['ordem'] = posicao
        partes = re.match(r'\s*dad[oa]s?\s+(.+?)[;,]\s*quando\s+(.+?)[;,]\s*ent[aã]o\s+(.+)', str(item.get('texto')), re.I | re.S)
        if classe == 'CA' and partes:
            item.update(zip(('dado', 'quando', 'entao'), partes.groups()))
        if outros:
            item['outros'] = outros
        item['vinculos'] = lista(item.get('vinculos'))
        registros.append(item)
    origem = velho.get('origem') if isinstance(velho.get('origem'), dict) else {}
    novo = vazio(velho.get('projeto') or 'Projeto')
    novo['meta'].update(revisao=numero(velho.get('revisao')), aceite_asis=str(origem.get('aceite') or ''))
    novo['registros'] = registros
    novo['decisoes'] = [x if isinstance(x, dict) else {'texto': str(x)} for x in lista(velho.get('decisoes'))]
    novo['historico'] = [x if isinstance(x, dict) else {'texto': str(x)} for x in lista(velho.get('historico'))]
    for posicao, bruta in enumerate(lista(velho.get('pendencias')), 1):
        bruta = bruta if isinstance(bruta, dict) else {'texto': str(bruta)}
        novo['pendencias'].append({'id': f'Q-{posicao:02d}', 'texto': bruta.get('texto', ''),
                                   'dono': bruta.get('dono') or 'A definir', 'bloqueia': bool(bruta.get('bloqueia'))})
    return novo


def vazio(projeto):
    return {'formato': FORMATO, 'meta': {'projeto': projeto, 'revisao': 0}, 'asis': None, 'registros': [],
            'decisoes': [], 'pendencias': [], 'historico': [], 'prototipo': {}}


def numero(valor):
    achado = re.search(r'\d+', str(valor or ''))
    return int(achado[0]) if achado else 0


def preparar(bruto, avisos):
    """O que não cabe no formato vai para "outros", com aviso: nada some e nada trava a gravação."""
    chave, item, outros = bruto['id'], {}, {}
    classe = tipo(chave)
    for campo, valor in bruto.items():
        if campo in ('de', 'outros', 'fixos'):
            continue
        if campo == 'observacoes':
            avisos.append(f'{chave}: observacoes só se registram no painel; ficou de fora')
            continue
        nome = campo if campo in CAMPOS[classe] else APELIDOS.get(campo, campo)
        if nome not in CAMPOS[classe]:
            outros[campo] = valor
            avisos.append(f'{chave}: campo "{campo}" não existe; ficou em outras informações')
            continue
        aceitos = aceitos_em(classe, nome)
        if aceitos and valor not in (None, ''):
            if opcao(valor) not in aceitos:
                outros[campo] = valor
                avisos.append(f'{chave}: {nome} "{valor}" não é aceito; use {", ".join(aceitos)}')
                continue
            valor = opcao(valor)
        if nome == 'manual':
            valor = slug(valor) in ('true', 'sim', 'manual')
        if nome == 'atende' and not isinstance(valor, dict):
            outros[campo] = valor
            avisos.append(f'{chave}: atende precisa dizer, por dor, sim, parcial, nao ou a_confirmar')
            continue
        item[nome] = list(lista(valor)) if nome in LISTAS else valor
    if isinstance(bruto.get('outros'), dict):
        outros.update(bruto['outros'])
    if outros:
        item['outros'] = outros
    return item


def procurar(registros, classe, referencia):
    """O registro importado do AS-IS que corresponde a um texto ou nome; None se houver dúvida."""
    alvo, iguais = slug(referencia), []
    for item in registros:
        if tipo(item['id']) == classe:
            nomes = [slug(item.get(c)) for c in ('id', 'texto', 'titulo', 'papel')]
            if alvo and alvo in nomes:
                return item['id']
            if len(alvo) > 11 and any(alvo in n or (len(n) > 11 and n in alvo) for n in nomes):
                iguais.append(item['id'])
    return iguais[0] if len(iguais) == 1 else None


def sem_nome(item):
    return not (item.get('texto') or item.get('titulo') or (tipo(item['id']) == 'PER' and item.get('papel')))


def do_mapa(item):
    """Importado do AS-IS e ainda não trabalhado."""
    return (item.get('estado') == 'pendente' and not item.get('observacoes') and
            bool(re.fullmatch(r'AS-IS v\S+', str(item.get('fonte') or ''))))


def manter_fixos(atual, item, avisos):
    """"fixos" são os campos definidos no painel, na conversa com o negócio: o bloco do agente não os troca."""
    for campo in lista(atual.get('fixos')):
        if campo not in item:
            continue
        if campo == 'vinculos':
            item['vinculos'] = list(dict.fromkeys(atual['vinculos'] + item['vinculos']))
        elif plano(atual.get(campo)) != plano(item[campo]):
            avisos.append(f"{item['id']}: {campo} continua \"{curto(atual.get(campo), 50) or 'vazio'}\", definido com o "
                          f"negócio; o agente propôs \"{curto(item.pop(campo), 50)}\"")


def plano(valor):
    return '' if valor is None else str(valor)


PARTES = ('meta', 'registros', 'remover', 'decisoes', 'pendencias')
LIVRE = 51  # o item do mapa que cede o número recomeça aqui, longe da sequência do agente


def bloco_de(pedido):
    """O bloco do pedido, com as partes que o agente deixou fora dele."""
    bloco = pedido.get('bloco') or {}
    return {**{p: pedido[p] for p in PARTES if p in pedido}, **bloco} if isinstance(bloco, dict) else bloco


def parecidas(um, outro):
    """Compara o começo das palavras longas: "diária" e "diariamente" contam como iguais."""
    a, b = ({p[:5] for p in slug(t).split('_') if len(p) > 3} for t in (um, outro))
    return len(a & b) > 2 and 5 * len(a & b) >= 3 * min(len(a), len(b))


def aplicar(dados, bloco, inicial=False):
    """Devolve (dados novos, erros, mudanças, avisos). Com erro, quem chama não grava.

    O id do agente vale sempre, porque ele o cita nas respostas seguintes sem ver o painel. "de" diz qual item do
    AS-IS ele retoma; o item do mapa que ocupava o número ganha outro.
    """
    novo, erros, mudou, avisos = copy.deepcopy(dados), [], [], []
    if not isinstance(bloco, dict):
        return novo, ['o bloco é um objeto JSON'], mudou, avisos
    for chave in bloco:
        if chave not in PARTES:
            avisos.append(f'"{chave}" não faz parte do bloco e ficou de fora')
    for chave, valor in (bloco.get('meta') or {}).items():
        if chave in META:
            novo['meta'][chave] = valor
        else:
            avisos.append(f'meta: "{chave}" não existe e ficou de fora')
    indice = {r['id']: r for r in novo['registros']}
    brutos = []
    for bruto in lista(bloco.get('registros')):
        if isinstance(bruto, dict) and RE_ID.fullmatch(str(bruto.get('id') or '')):
            brutos.append(bruto)
        else:
            chave = bruto.get('id') if isinstance(bruto, dict) else bruto
            erros.append(f'id "{chave or ""}": use OBJ, DOR, BM, ALT, RF, RNF, CA, TB, PER, D, RN, BEN ou PT com hífen e '
                         'dois dígitos (RF-01), ou R0 a R9 para entregas')
    base, troca, unir, origem, tomados, ceder = list(novo['registros']), {}, [], {}, set(), []
    usados = set(indice) | {b['id'] for b in brutos}
    citados = {procurar(base, tipo(b['id']), r) for b in brutos for r in lista(b.get('de'))}
    for bruto in brutos:
        chave, classe, achados = bruto['id'], tipo(bruto['id']), []
        dono = indice.get(chave)
        cede = dono is not None and classe != 'R' and (inicial or do_mapa(dono))
        for referencia in lista(bruto.get('de')):
            achado = procurar(base, classe, referencia)
            if achado and achado not in achados and achado not in tomados:
                achados.append(achado)
            elif not achado and (inicial or not dono):
                avisos.append(f'{chave}: "{curto(referencia, 60)}" não foi encontrado no AS-IS')
        if not achados and cede and not sem_nome(bruto):
            achado = procurar(base, classe, bruto.get('texto') or bruto.get('titulo') or bruto.get('papel'))
            if achado and achado not in tomados and (inicial or do_mapa(indice[achado])):
                achados = [achado]
        if (inicial and cede and sem_nome(bruto) and not lista(bruto.get('de')) and chave not in origem
                and chave not in tomados and chave not in citados):
            achados = [chave]
            avisos.append(f'{chave}: veio só com o número; completou "{curto(nome_de(dono), 60)}"')
        if chave in origem or (dono and not cede and chave not in achados):
            if chave not in origem:
                origem[chave] = chave
                tomados.add(chave)
            unir += [(outro, origem[chave]) for outro in achados]
            tomados.update(achados)
            continue
        if chave in achados:
            achados.sort(key=lambda a: a != chave)
        elif cede and (achados or inicial):
            ceder.append(chave)
        elif dono:
            tomados.add(chave)
        origem[chave] = achados[0] if achados else chave
        tomados.update(achados)
        if achados and achados[0] != chave:
            troca[achados[0]] = chave
        unir += [(outro, achados[0]) for outro in achados[1:]]
    for chave in ceder:
        if chave not in tomados:
            troca[chave] = novo_id(tipo(chave), usados, LIVRE)
    somar = []
    for chave, destino in unir:
        if chave in indice and destino in indice and chave != destino:
            velho = indice.pop(chave)
            novo['registros'].remove(velho)
            for outro in novo['registros']:
                outro['vinculos'] = list(dict.fromkeys(destino if v == chave else v for v in outro['vinculos']))
            somar.append((troca.get(destino, destino), lista(velho.get('asis')), curto(nome_de(velho)),
                          lista(velho.get('observacoes'))))
    for item in novo['registros']:
        item['id'] = troca.get(item['id'], item['id'])
        item['vinculos'] = [troca.get(v, v) for v in item['vinculos']]
        if isinstance(item.get('atende'), dict):
            item['atende'] = {troca.get(c, c): v for c, v in item['atende'].items()}
    indice = {r['id']: r for r in novo['registros']}
    for bruto in brutos:
        item = preparar(bruto, avisos)
        if item['id'] in indice:
            manter_fixos(indice[item['id']], item, avisos)
            if 'outros' in item:
                item['outros'] = {**(indice[item['id']].get('outros') or {}), **item['outros']}
            indice[item['id']].update(item)
            mudou.append(f"{item['id']} atualizado")
        else:
            if sem_nome(item):
                referencia = next(iter(lista(bruto.get('de'))), None)
                if referencia and isinstance(referencia, str):
                    item['texto'] = referencia
                elif tipo(item['id']) in ('DOR', 'OBJ', 'RF', 'RNF'):
                    avisos.append(f"{item['id']}: veio sem nome; edite no painel ou peça ao agente")
            indice[item['id']] = {'estado': 'pendente', 'vinculos': [], **item}
            novo['registros'].append(indice[item['id']])
            mudou.append(f"{item['id']} novo")
    for destino, asis, nome, observacoes in somar:
        indice[destino]['asis'] = list(dict.fromkeys(lista(indice[destino].get('asis')) + asis))
        if observacoes:
            indice[destino]['observacoes'] = lista(indice[destino].get('observacoes')) + observacoes
        novo['historico'].append({'texto': f'"{nome}" unido a {destino}'})
        mudou.append(f'"{nome}" unido a {destino}')
    for pedido in lista(bloco.get('remover')):
        chave = pedido.get('id') if isinstance(pedido, dict) else pedido
        motivo = pedido.get('motivo') if isinstance(pedido, dict) else None
        if chave not in indice or not motivo:
            erros.append(f'remover {chave}: informe um id existente e o motivo')
            continue
        novo['historico'].append({'texto': f'{chave} retirado ({curto(nome_de(indice[chave]))}): {motivo}'})
        novo['registros'].remove(indice.pop(chave))
        afetados = [r['id'] for r in novo['registros'] if chave in r['vinculos']]
        for outro in afetados:
            indice[outro]['vinculos'].remove(chave)
        mudou.append(f'{chave} retirado' + (f"; rever {', '.join(afetados)}" if afetados else ''))
    for decisao in lista(bloco.get('decisoes')):
        if isinstance(decisao, dict) and decisao.get('texto') and decisao.get('quem'):
            novo['decisoes'].append(decisao)
            mudou.append('decisão registrada')
        else:
            erros.append('decisoes: informe texto e quem decidiu')
    usados = {p['id'] for p in novo['pendencias']}
    pedidas, novas = set(), []
    for bruta in lista(bloco.get('pendencias')):
        campo = 'texto' if inicial else 'id'
        atual = next((p for p in novo['pendencias'] if isinstance(bruta, dict) and bruta.get(campo)
                      and slug(p.get(campo)) == slug(bruta[campo])), None)
        if not inicial and not atual and isinstance(bruta, dict) and bruta.get('texto'):
            atual = next((p for p in novo['pendencias'] if not p.get('resposta')
                          and slug(p.get('texto')) == slug(bruta['texto'])), None)
            if atual:
                bruta = {**bruta, 'id': atual['id']}
        pedido = str(bruta.get('id') or '') if isinstance(bruta, dict) and (atual or bruta.get('texto')) else ''
        chave = pedido if re.fullmatch(r'Q-[0-9]{2}', pedido) and pedido not in pedidas else None
        if inicial and chave:
            for outra in novo['pendencias']:
                if outra['id'] == chave and outra is not atual:
                    outra['id'] = novo_id('Q', usados, LIVRE)
        if atual:
            chave = chave or atual['id']
            atual.update({**bruta, 'id': chave})
            usados.add(chave)
            pedidas.add(chave)
            mudou.append(f"{atual['id']} " + ('resolvida' if bruta.get('resposta') else 'atualizada'))
        elif isinstance(bruta, dict) and bruta.get('texto'):
            chave = chave or novo_id('Q', usados)
            usados.add(chave)
            pedidas.add(chave)
            novas.append({'dono': 'A definir', 'bloqueia': False, **bruta, 'id': chave})
            novo['pendencias'].append(novas[-1])
            mudou.append(f'{chave} nova')
        else:
            erros.append('pendencias: informe texto e dono, ou o id de uma pendência existente com a resposta')
    for nova in novas:
        for outra in novo['pendencias'][:novo['pendencias'].index(nova)]:
            if not outra.get('resposta') and parecidas(outra.get('texto'), nova.get('texto')):
                avisos.append(f"{nova['id']}: parece repetir {outra['id']}, \"{curto(outra['texto'], 60)}\". "
                              f"Se for a mesma, use {outra['id']}")
                break
    for item in novo['registros']:
        for ref in item['vinculos']:
            if ref not in indice:
                avisos.append(f"{item['id']}: vínculo com {ref}, que não existe, ficou de fora")
        item['vinculos'] = [ref for ref in item['vinculos'] if ref in indice]
    return novo, erros, mudou, avisos
