# Gerado por ferramentas/montar_skills.py a partir de: produto/arquiteto-de-solucao/codigo/painel_modelo.py produto/arquiteto-de-solucao/codigo/painel_mapa.py produto/arquiteto-de-solucao/codigo/painel_dados.py produto/arquiteto-de-solucao/codigo/painel_conferencia.py produto/arquiteto-de-solucao/codigo/painel_prompt.py produto/arquiteto-de-solucao/codigo/painel_arquivos.py produto/arquiteto-de-solucao/codigo/cli_painel.py. Não edite aqui.

# ==== produto/arquiteto-de-solucao/codigo/painel_modelo.py
"""Painel da solução: aplica as mudanças nos dados, grava no modelo HTML, relê e confere.

Uso: python painel.py '{"acao": "ler"}'   ou   python painel.py pedido.json
"""
import copy
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter
from decimal import Decimal
from urllib.parse import quote

FORMATO = 'solucao-2'
MODELO, KIT = 'painel.html', 'kit-prototipo.html'
LIMITE_SAIDA = 9000
RE_DADOS = re.compile(r'(<script id="solucao-data" type="application/json">)([\s\S]*?)(</script>)')
RE_PROTO = re.compile(r'(<script id="solucao-prototipo" type="application/json">)([\s\S]*?)(</script>)')
RE_KIT = re.compile(r'(<script id="solucao-kit" type="application/json">)([\s\S]*?)(</script>)')
RE_MAPA = re.compile(r'<script id="map-data" type="application/json">([\s\S]*?)</script>')
RE_ID = re.compile(r'(OBJ|DOR|BM|ALT|RF|RNF|CA|TB|PER|D|RN|BEN|PT)-\d{2,}|R\d')

COMUNS = 'id titulo texto fonte estado vinculos outros'.split()
CAMPOS = {chave: COMUNS + campos.split() for chave, campos in {
    'OBJ': 'indicador hoje meta',
    'DOR': 'asis papel impacto urgencia frequencia quanto causa consequencia ordem onda racional beneficio',
    'BM': 'tipo status cobre lacuna proxima_acao dono',
    'ALT': 'decisao atende pros contras risco muda_decisao motivo',
    'RF': 'moscow racional persona entrada saida excecao validador',
    'RNF': 'categoria moscow racional verificar validador',
    'CA': 'dado quando entao validador evidencia',
    'TB': 'ordem papel mudanca asis antes depois entrada saida excecao sistemas',
    'PER': 'papel hoje depois impacto quantos preparo',
    'D': 'tipo manual onde dono uso atualizacao campos precisa tratamento destino qualidade',
    'RN': 'hoje tratamento formula exemplo dono',
    'R': 'tipo objetivo publico hipotese testar sucesso avancar valor dependencias riscos',
    'BEN': 'base unidade anos formula premissas dono',
    'PT': 'roteiro esperado resultado teste negocio versao',
}.items()}
NIVEL = ('alto', 'medio', 'baixo')
VALORES = {
    'estado': ('confirmado', 'hipotese', 'pendente'), 'impacto': NIVEL, 'urgencia': NIVEL,
    'onda': ('agora', 'depois', 'fora'), 'moscow': ('must', 'should', 'could', 'wont'),
    'mudanca': ('nova', 'alterada', 'automatizada', 'mantida', 'removida'),
    'decisao': ('escolhida', 'avaliar', 'descartada'),
    'status': ('consultado', 'nao_consultado', 'pendente', 'dispensado'),
    'destino': ('integrar', 'automatizar', 'estruturar', 'manter', 'aposentar'),
    'tratamento': ('manter', 'alterar', 'nova', 'aposentar'),
    'teste': ('passou', 'falhou', 'nao_testado'), 'negocio': ('aprovado', 'ajustar', 'pendente'),
}
TIPOS_DE = {'BM': ('mercado', 'global', 'interno'), 'R': ('poc', 'mvp', 'release')}
LISTAS = ('vinculos', 'asis', 'sistemas', 'campos', 'dependencias', 'riscos')
META = 'projeto area pm sponsor manchete resumo decisao porte gate marco aceite_asis'.split()
ABAS = (('dores', 'Dores'), ('alternativas', 'Alternativas'), ('requisitos', 'Objetivos & requisitos'),
        ('jornada', 'Jornada'), ('dados', 'Dados & regras'), ('entregas', 'Entregas'), ('prototipo', 'Protótipo'))
APELIDOS = {'prioridade': 'moscow', 'gatilho_entrada': 'entrada', 'validador_proposto': 'validador',
            'evidencia_esperada': 'evidencia', 'dependencia_risco': 'risco', 'restricoes': 'lacuna',
            'evidencia_que_muda_decisao': 'muda_decisao', 'cobertura': 'pros', 'capacidade': 'cobre', 'area': 'papel'}
SINONIMOS = {'alta': 'alto', 'media': 'medio', 'baixa': 'baixo', 'must_have': 'must', 'should_have': 'should',
             'could_have': 'could', 'wont_have': 'wont', 'automatica': 'automatizada', 'confirmada': 'confirmado'}


class Falha(Exception):
    pass


def lista(valor):
    return valor if isinstance(valor, list) else [] if valor in (None, '') else [valor]


def slug(valor):
    limpo = unicodedata.normalize('NFD', re.sub(r"['’]", '', str(valor or ''))).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '_', limpo.lower()).strip('_')


def opcao(valor):
    return SINONIMOS.get(slug(valor), slug(valor))


def aceitos_em(classe, nome):
    if nome == 'tipo':
        return TIPOS_DE.get(classe)
    return None if nome == 'tratamento' and classe != 'RN' else VALORES.get(nome)


def tipo(chave):
    return chave.split('-')[0] if '-' in chave else 'R'


def curto(valor, tamanho=90):
    valor = re.sub(r'\s+', ' ', str(valor or '')).strip()
    return valor if len(valor) <= tamanho else valor[:tamanho - 1] + '…'


def nome_de(item):
    return item.get('titulo') or item.get('texto') or item.get('papel') or item['id']


def novo_id(prefixo, usados, numero=1):
    while f'{prefixo}-{numero:02d}' in usados:
        numero += 1
    usados.add(f'{prefixo}-{numero:02d}')
    return f'{prefixo}-{numero:02d}'

# ==== produto/arquiteto-de-solucao/codigo/painel_mapa.py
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

# ==== produto/arquiteto-de-solucao/codigo/painel_dados.py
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

# ==== produto/arquiteto-de-solucao/codigo/painel_conferencia.py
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

# ==== produto/arquiteto-de-solucao/codigo/painel_prompt.py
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

# ==== produto/arquiteto-de-solucao/codigo/painel_arquivos.py
# ---------------------------------------------------------------- arquivos

def achar_asset(nome):
    lugares = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', nome)]
    for raiz in ('/home/oai/skills', '/mnt/skills', '/mnt/data'):
        for pasta, _, arquivos in os.walk(raiz):
            if nome in arquivos:
                lugares.append(os.path.join(pasta, nome))
    for caminho in lugares:
        if os.path.isfile(caminho):
            with open(caminho, encoding='utf-8') as arquivo:
                return arquivo.read()
    raise Falha(f'{nome} não está na pasta assets da skill solucao-entrega; suba o ZIP completo de novo')


def pasta_de_trabalho():
    if os.environ.get('SOLUCAO_PASTA'):
        return os.environ['SOLUCAO_PASTA']
    # O Copilot também tem /mnt/user-data/outputs, mas só entrega o que está em /mnt/data.
    return next((p for p in ('/mnt/data', '/mnt/user-data/outputs') if os.path.isdir(p) and os.access(p, os.W_OK)), os.getcwd())


def entregar(destino):
    link = f"[{os.path.basename(destino)}](sandbox:{quote(destino)})" if destino.startswith('/mnt/data/') else destino
    return f'ENTREGAR 1 ARQUIVO, com link de download. Copie o link como está: {link}'


def pastas_de_leitura(pasta):
    extras = [] if os.environ.get('SOLUCAO_PASTA') else ['/mnt/user-data/uploads', '/mnt/data']
    vistas, saida = set(), []
    for caminho in [pasta] + extras:
        if os.path.isdir(caminho) and os.path.realpath(caminho) not in vistas:
            vistas.add(os.path.realpath(caminho))
            saida.append(caminho)
    return saida


def carregar(texto):
    try:
        return json.loads(texto)
    except (ValueError, TypeError):
        return None


def ler_arquivo(caminho):
    """{'painel'|'mapa': dados} conforme o arquivo; None se não for nenhum dos dois. Nada é executado."""
    try:
        with open(caminho, encoding='utf-8-sig') as arquivo:
            texto = arquivo.read()
    except (OSError, UnicodeDecodeError):
        return None
    solucao, mapa = re.search(r'<script[^>]*id="solucao-data"[^>]*>([\s\S]*?)</script>', texto), RE_MAPA.search(texto)
    dados = carregar(solucao[1] if solucao else mapa[1] if mapa else texto)
    if not isinstance(dados, dict):
        return None
    saida = {'arquivo': caminho, 'mtime': os.path.getmtime(caminho), 'prototipo': None}
    if dados.get('formato') == 'solucao-1':
        return {**saida, 'painel': migrar(dados), 'migrado': True}
    if dados.get('formato') == FORMATO:
        embutido = RE_PROTO.search(texto)
        return {**saida, 'painel': dados, 'prototipo': carregar(embutido[2]) if embutido else None}
    if isinstance(dados.get('meta'), dict) and dados['meta'].get('projeto') and 'fluxos' in dados:
        return {**saida, 'mapa': dados}
    return None


def listar(pasta):
    achados = []
    for onde in pastas_de_leitura(pasta):
        for nome in sorted(os.listdir(onde)):
            if nome != NOME_EXEMPLO and nome.lower().endswith(('.html', '.htm', '.json', '.txt')):
                lido = ler_arquivo(os.path.join(onde, nome))
                if lido:
                    achados.append(lido)
    return achados


def achar(pasta, nome):
    for onde in pastas_de_leitura(pasta):
        for arquivo in os.listdir(onde):
            if slug(arquivo) == slug(os.path.basename(str(nome))):
                return os.path.join(onde, arquivo)
    raise Falha(f'"{nome}" não está nesta conversa; peça para anexar o arquivo')


def escolher(pasta, pedido, especie):
    if pedido.get(especie):
        lido = ler_arquivo(achar(pasta, pedido[especie]))
        if not lido or especie not in lido:
            raise Falha(f'"{pedido[especie]}" não é um {"mapa AS-IS" if especie == "mapa" else "painel da solução"}')
        return lido
    achados = [a for a in listar(pasta) if especie in a]
    if pedido.get('projeto') and especie == 'painel':
        achados = [a for a in achados if slug(a[especie]['meta']['projeto']) == slug(pedido['projeto'])]
    projetos = {slug(a[especie]['meta']['projeto']): a[especie]['meta']['projeto'] for a in achados}
    if len(projetos) > 1:
        raise Falha(f'há arquivos de mais de um projeto ({", ".join(projetos.values())}): informe "{especie}" com o nome do arquivo')
    # A revisão do mapa recomeça a cada versão (v1 r05, v2 r01): a versão vem primeiro.
    recente = lambda a: (numero(a[especie]['meta'].get('versao')), numero(a[especie]['meta'].get('revisao')), a['mtime'])
    return max(achados, key=recente) if achados else None


def nome_seguro(projeto):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w .\-]', ' ', str(projeto))).strip(' .') or 'Projeto'


def embutir(modelo, dados, prototipo):
    js = lambda objeto: json.dumps(objeto, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace('<', '\\u003c')
    for marca, valor in ((RE_DADOS, dados), (RE_PROTO, prototipo), (RE_KIT, achar_asset(KIT))):
        if not marca.search(modelo):
            raise Falha('o modelo do painel está incompleto; suba o ZIP da skill de novo')
        modelo = marca.sub(lambda m: m[1] + js(valor) + m[3], modelo, count=1)
    return modelo


def gravar(pasta, dados, prototipo, resumo):
    dados = copy.deepcopy(dados)
    meta = dados['meta']
    meta['revisao'] = numero(meta.get('revisao')) + 1
    caminho = lambda: os.path.join(pasta, f"Solução {nome_seguro(meta['projeto'])} r{meta['revisao']:02d}.html")
    while os.path.exists(caminho()):
        meta['revisao'] += 1
    dados['historico'].append({'revisao': f"r{meta['revisao']:02d}", 'texto': resumo})
    abas, totais = conferir(dados)
    destino = caminho()
    with open(destino, 'w', encoding='utf-8', newline='\n') as arquivo:
        arquivo.write(embutir(achar_asset(MODELO), dados, prototipo))
    volta = ler_arquivo(destino)
    if not volta or volta.get('painel') != dados or volta['prototipo'] != prototipo:
        os.remove(destino)
        raise Falha('o arquivo gravado não conferiu com os dados; nada foi entregue')
    return destino, dados, abas, totais

# ==== produto/arquiteto-de-solucao/codigo/cli_painel.py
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
