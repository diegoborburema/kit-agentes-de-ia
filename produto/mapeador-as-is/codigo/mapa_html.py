# ---------------------------------------------------------------- arquivos: ler e gravar o mapa no HTML
import glob
import os
import time

VERSAO_SCRIPT = "1.0.0"
MODELO, EXEMPLO = "mapa-as-is.html", "exemplo-mapa.json"
RE_DADOS = re.compile(r'(<script id="map-data" type="application/json">)([\s\S]*?)(</script>)')
RE_ESTADO = re.compile(r'(<script id="map-state" type="application/json">)([\s\S]*?)(</script>)')


def achar_asset(nome):
    """O arquivo de assets/ da skill: ao lado do script ou, se a pasta mudou de lugar, em qualquer pasta de skills."""
    aqui = globals().get("__file__")
    lugares = [os.path.join(os.path.dirname(os.path.abspath(aqui)), "..", "assets", nome)] if aqui else []
    for raiz in ("/home/oai/skills", "/mnt/skills"):
        lugares += sorted(glob.glob(os.path.join(raiz, "**", nome), recursive=True))
    for c in lugares:
        if os.path.isfile(c):
            with open(c, encoding="utf-8") as f:
                return f.read()
    return None


def _json(t):
    try:
        return json.loads(t)
    except (ValueError, TypeError):
        return None


def ler_arquivo(caminho):
    """{"mapa", "estado"} do HTML do mapa, do mapeamento.json ou de um backup de notas; None se não for nada disso."""
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            t = f.read()
    except (OSError, UnicodeDecodeError):
        return None
    m = RE_DADOS.search(t)
    if m:
        e = RE_ESTADO.search(t)
        mapa, estado = _json(m[2]), _json(e[2]) if e else None
    else:
        o = _json(t) if t.lstrip().startswith("{") else None
        if not isinstance(o, dict):
            return None
        mapa, estado = (None, o) if o.get("app") == "mapa_asis" and "meta" not in o else (o, None)
    if mapa is not None and not (isinstance(mapa, dict) and isinstance(mapa.get("meta"), dict) and mapa["meta"].get("projeto")):
        mapa = None
    if mapa is None and not (isinstance(estado, dict) and estado.get("projeto")):
        return None
    if mapa:
        mapa.pop("_pend", None)
        normalizar_ids(mapa)
    return {"arquivo": caminho, "mapa": mapa, "estado": estado0(estado), "bruto": estado or {}, "mtime": os.path.getmtime(caminho)}


def numero(x):
    m = re.match(r"\s*(\d+)", str(x or ""))
    return int(m[1]) if m else 0


def projeto_de(a):
    return a["mapa"]["meta"]["projeto"] if a["mapa"] else a["estado"].get("projeto")


def recencia(a):
    """Mais novo: maior versão, depois a gravação mais recente (_rev), depois as notas mais recentes."""
    m = a["mapa"]
    return (numero(m["meta"].get("versao")), m.get("_rev") or 0, a["estado"].get("t") or 0, a["mtime"])


def pastas_de_leitura(pasta):
    """Onde procurar os mapas: a pasta de gravação e a dos anexos. No Copilot é a mesma; no Claude, são duas."""
    extras = os.environ["MAPA_ANEXOS"].split(os.pathsep) if os.environ.get("MAPA_ANEXOS") else \
        [] if os.environ.get("MAPA_PASTA") else ["/mnt/user-data/uploads", "/mnt/data"]
    return [pasta] + [x for x in extras if os.path.isdir(x) and os.path.realpath(x) != os.path.realpath(pasta)]


def listar(pasta):
    out = []
    for onde, f in [(x, f) for x in pastas_de_leitura(pasta) for f in sorted(os.listdir(x))]:
        if f.lower().endswith((".html", ".htm", ".json", ".txt")) and not f.startswith("Exemplo de mapa AS IS"):
            a = ler_arquivo(os.path.join(onde, f))
            if a:
                out.append(a)
    return out


class Falha(Exception):
    pass


def achar_nome(pasta, nome):
    for onde, f in [(x, f) for x in pastas_de_leitura(pasta) for f in os.listdir(x)]:
        if norm(f) == norm(os.path.basename(str(nome))):
            a = ler_arquivo(os.path.join(onde, f))
            if not a:
                raise Falha(f'"{f}" não é um mapa AS IS (nem HTML do mapa, nem mapeamento.json, nem backup de notas)')
            return a
    raise Falha(f'"{nome}" não está nesta conversa: peça para o usuário anexar o arquivo')


def escolher_base(pasta, pedido):
    """O mapa a atualizar: o arquivo pedido ou o mais recente do projeto."""
    if pedido.get("arquivo"):
        a = achar_nome(pasta, pedido["arquivo"])
        if not a["mapa"]:
            raise Falha(f'"{os.path.basename(a["arquivo"])}" só tem notas: anexe também o HTML do mapa')
        return a
    mapas = [a for a in listar(pasta) if a["mapa"]]
    alvo = pedido.get("projeto") or next((b.get("projeto") for b in arr(pedido.get("bloco")) if isinstance(b, dict)), None)
    if not mapas:
        raise Falha('não há mapa nesta conversa: peça o HTML mais recente do mapa, ou comece um com {"acao": "novo"}')
    if alvo:
        mapas = [a for a in mapas if slug(projeto_de(a)) == slug(alvo)] or mapas
    nomes = sorted({projeto_de(a) for a in mapas}, key=slug)
    if len({slug(x) for x in nomes}) > 1:
        raise Falha(f"há mapas de mais de um projeto ({', '.join(nomes)}): diga qual em \"projeto\" ou \"arquivo\"")
    return max(mapas, key=recencia)


def nome_arquivo(d, ext=".html"):
    proj = re.sub(r"\s+", " ", re.sub(r"[^\w .\-]", " ", str(d["meta"]["projeto"]))).strip(" .") or "Mapa"
    return f"Mapa AS IS {proj} v{d['meta']['versao']} r{d['meta'].get('revisao') or 1:02d}{ext}"


def embutir(modelo, d, estado):
    def js(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if not RE_DADOS.search(modelo) or not RE_ESTADO.search(modelo):
        raise Falha("o modelo do HTML em assets/ está incompleto; suba de novo a skill mapa-codigo")
    modelo = RE_DADOS.sub(lambda m: m[1] + js(d) + m[3], modelo, count=1)
    return RE_ESTADO.sub(lambda m: m[1] + js(estado) + m[3], modelo, count=1)


def gravar(pasta, d, estado, versao_antes, limpo=False):
    """Grava o HTML numa revisão nova (r01, r02…), sem apagar as anteriores, relê e confere."""
    modelo = achar_asset(MODELO)
    if not modelo:
        raise Falha("o modelo do HTML não foi encontrado na skill; suba de novo o .zip da mapa-codigo com a pasta assets/")
    meta = d["meta"]
    meta["revisao"] = 1 if meta["versao"] != versao_antes else numero(meta.get("revisao")) + 1
    while os.path.exists(os.path.join(pasta, nome_arquivo(d))):
        meta["revisao"] += 1
    d["_rev"] = max(int(time.time() * 1000), (d.get("_rev") or 0) + 1)
    if limpo:
        estado = {"app": "mapa_asis", "projeto": meta["projeto"], "versao": meta["versao"], "limpo": True}
    destino = os.path.join(pasta, nome_arquivo(d))
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(embutir(modelo, d, estado))
    volta = ler_arquivo(destino)
    if not volta or volta["mapa"] != d:
        os.remove(destino)
        raise Falha("o arquivo gravado não conferiu com o mapa; nada foi entregue")
    return destino
