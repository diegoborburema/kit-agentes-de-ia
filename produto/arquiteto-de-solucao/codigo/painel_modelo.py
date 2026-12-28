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
