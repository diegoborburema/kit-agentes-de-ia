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
