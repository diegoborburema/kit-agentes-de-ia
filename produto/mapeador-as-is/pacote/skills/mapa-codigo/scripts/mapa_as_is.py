# Gerado por ferramentas/montar_skills.py a partir de: produto/mapeador-as-is/codigo/mapa_modelo.py produto/mapeador-as-is/codigo/mapa_pendencias.py produto/mapeador-as-is/codigo/mapa_validacao.py produto/mapeador-as-is/codigo/mapa_html.py produto/mapeador-as-is/codigo/cli_mapa.py. Não edite aqui.

# ==== produto/mapeador-as-is/codigo/mapa_modelo.py
#!/usr/bin/env python3
"""Mapeador AS IS: lê, atualiza, valida e grava o mapa AS IS (HTML interativo de um arquivo).

O mapa é um JSON dentro do HTML (bloco "map-data"), com as validações do time ao lado (bloco "map-state"). O agente
manda um pedido em JSON como argumento, e o script devolve o HTML novo. Só a biblioteca padrão.
As regras deste arquivo são as mesmas do HTML (assets/mapa-as-is.html): mudou aqui, mude lá. O conferir_codigo.py compara.
"""
import copy
import datetime
import json
import re
import unicodedata

COL_ORDEM = ["pessoas", "personas", "sistemas", "regras", "macro", "fluxos", "etapas", "indicadores", "oportunidades",
             "kpis", "glossario", "fontes", "sessoes", "perguntas", "extras"]
COL_NOME = {"pessoas": "pessoa", "personas": "persona", "sistemas": "ferramenta", "regras": "regra", "macro": "macroetapa",
            "fluxos": "fluxo", "etapas": "atividade", "indicadores": "indicador", "oportunidades": "oportunidade",
            "kpis": "KPI", "glossario": "termo do glossário", "fontes": "fonte", "sessoes": "sessão",
            "perguntas": "grupo de perguntas", "extras": "seção extra"}
SET_OBJ = ["meta", "contexto", "validacao", "solucao", "calendario"]
CAMPOS_BLOCO = ["mapa_asis", "projeto", "resumo", "set", "upsert", "listas", "substituir", "remover", "aceite", "versao_base"]
# o que o aceite do negócio cobre: mudou algo aqui, o aceite anterior deixa de valer
COBERTO = ["contexto", "macro", "personas", "fluxos", "sistemas", "regras", "indicadores"]
CH_ITEM = ["texto", "acao", "indicador", "titulo", "nome", "termo", "rotulo", "oque", "dia"]
FORA_DO_ITEM = ("id", "apos", "antes", "novo", "remover")


def arr(x):
    return x if isinstance(x, list) else ([] if x is None or x == "" else [x])


def norm(s):
    s = unicodedata.normalize("NFD", ("" if s is None else str(s)).lower())
    return re.sub(r"[\u0300-\u036f]", "", s)


def slug(s):
    return re.sub(r"^_|_$", "", re.sub(r"[^a-z0-9]+", "_", norm(s)))


def curto(s, n):
    s = str(s or "")
    return s[:n - 1] + "…" if len(s) > n else s


def data_br(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(s or ""))
    return f"{m[3]}/{m[2]}/{m[1]}" if m else str(s or "")


def hoje_iso():
    """Data de hoje no fuso de Brasília (o ambiente do Copilot roda em UTC)."""
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3)).date().isoformat()


def eh_num(x):
    return bool(re.match(r"^\d+$", "" if x is None else str(x)))


def eh_inteiro(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ---------------------------------------------------------------- ids estáveis de tarefas e perguntas
def numerar(dono, campo, txt):
    """Todo item vira objeto com id numérico em texto. Sem nenhum id, vale a posição (mapas antigos). O _nid guarda o
    próximo número, que nunca é reaproveitado."""
    lista = [x if isinstance(x, dict) else {txt: str(x)} for x in arr(dono.get(campo))]
    n = int(dono["_nid"]) if eh_inteiro(dono.get("_nid")) else 0
    if not n and not any(eh_num(x.get("id")) for x in lista):
        for i, x in enumerate(lista):
            x["id"] = str(i)
    for x in lista:
        if eh_num(x.get("id")):
            n = max(n, int(x["id"]) + 1)
    usados = set()
    for x in lista:
        if not eh_num(x.get("id")) or str(x["id"]) in usados:
            x["id"] = str(n)
            n += 1
        x["id"] = str(x["id"])
        usados.add(x["id"])
    dono[campo] = lista
    dono["_nid"] = n


def normalizar_ids(d):
    for f in arr(d.get("fluxos")):
        if isinstance(f, dict):
            for s in arr(f.get("etapas")):
                if isinstance(s, dict):
                    numerar(s, "tarefas", "acao")
    grupos = [g for g in arr(d.get("perguntas"))]
    usados = {g["id"] for g in grupos if isinstance(g, dict) and g.get("id")}
    for i, g in enumerate(grupos):
        if not isinstance(g, dict):
            continue
        if not g.get("id"):
            k = f"q{i}"
            while k in usados:
                k += "x"
            g["id"] = k
            usados.add(k)
        numerar(g, "itens", "texto")
    return d


# ---------------------------------------------------------------- listas dentro de um item
class Resultado:
    def __init__(self):
        self.log, self.avisos, self.erros, self.sem_mudanca = [], [], [], 0

    def reg(self, acao, tipo, texto=""):
        self.log.append((acao, tipo, texto))


def chave_lista(x):
    if not isinstance(x, dict):
        return norm(x).strip()
    for c in CH_ITEM:
        if x.get(c) is not None:
            return norm(x[c]).strip()
    return json.dumps(x, ensure_ascii=False)


def tem_chave(x):
    return not isinstance(x, dict) or any(x.get(c) is not None for c in CH_ITEM)


def rot_lista(x):
    if not isinstance(x, dict):
        return curto(x, 50)
    for c in CH_ITEM:
        if x.get(c) is not None:
            return curto(x[c], 50)
    return curto(json.dumps(x, ensure_ascii=False), 50)


def achar(lista, x, ids):
    if ids and isinstance(x, dict) and x.get("id") is not None:
        for j, y in enumerate(lista):
            if isinstance(y, dict) and str(y.get("id")) == str(x["id"]):
                return j
    k = chave_lista(x)
    for j, y in enumerate(lista):
        if chave_lista(y) == k:
            return j
    if k.endswith("…") and len(k) > 40:
        ach = [j for j, y in enumerate(lista) if chave_lista(y).startswith(k[:-1])]
        if len(ach) == 1:
            return ach[0]
    return -1


def juntar_item(y, x):
    if not isinstance(x, dict):
        return y
    o = copy.deepcopy(y) if isinstance(y, dict) else {"texto": y}
    ident, tx = o.get("id"), chave_lista(o)
    for k, v in x.items():
        if k in FORA_DO_ITEM:
            continue
        if v is None:
            o.pop(k, None)
        elif k == "texto" and str(v).endswith("…") and tx.startswith(norm(v).strip()[:-1]):
            continue
        else:
            o[k] = copy.deepcopy(v)
    if x.get("novo") is not None:
        o["acao" if o.get("acao") is not None else "texto"] = str(x["novo"])
    if ident is not None:
        o["id"] = ident
    return o


def com_ids(campo):
    return campo in ("tarefas", "itens")


def simplificar(o, campo):
    return o["texto"] if isinstance(o, dict) and not com_ids(campo) and list(o) == ["texto"] else o


def novo_da_lista(x, campo):
    if isinstance(x, dict):
        o = {k: copy.deepcopy(v) for k, v in x.items() if v is not None and k not in ("apos", "antes", "novo", "remover")}
        if com_ids(campo):
            o.pop("id", None)
    else:
        o = {"acao": str(x)} if campo == "tarefas" else {"texto": str(x)} if campo == "itens" else x
    return simplificar(o, campo)


def trocar_lista(dono, campo, nova, onde, b, R):
    """A lista enviada troca a atual. Se algum item sumiria, só passa com o caminho em "substituir"."""
    lista, usados, out = arr(dono.get(campo)), set(), []
    for x in arr(nova):
        i = achar(lista, x, com_ids(campo))
        if i > -1 and i not in usados:
            usados.add(i)
            out.append(simplificar(juntar_item(lista[i], x), campo))
        else:
            if com_ids(campo) and isinstance(x, dict) and x.get("id") is not None and lista:
                R.avisos.append(f"{onde}: não há item com id {x['id']}; “{rot_lista(x)}” entrou como novo.")
            out.append(novo_da_lista(x, campo))
    fora = [x for i, x in enumerate(lista) if i not in usados]
    if fora and onde not in arr(b.get("substituir")):
        R.erros.append(f"{onde}: a lista enviada apagaria {len(fora)} de {len(lista)} item(ns): "
                       + ", ".join(f"“{rot_lista(x)}”" for x in fora[:4]) + ("…" if len(fora) > 4 else "")
                       + '. Para acrescentar ou alterar, use "listas"; para apagar mesmo, inclua "substituir": ["' + onde + '"].')
    dono[campo] = out
    if campo == "tarefas":
        numerar(dono, "tarefas", "acao")


def por_na_lista(lista, y, x, onde, R):
    ref = (x.get("apos") if x.get("apos") is not None else x.get("antes")) if isinstance(x, dict) else None
    if ref is None:
        lista.append(y)
    elif ref == "inicio":
        lista.insert(0, y)
    else:
        i = achar(lista, {"id": ref, "texto": str(ref)}, True)
        if i < 0:
            R.avisos.append(f"{onde}: '{ref}' não encontrado; o item foi para o fim.")
            lista.append(y)
        else:
            lista.insert(i + 1 if x.get("apos") is not None else i, y)


def editar_lista(dono, campo, itens, onde, R):
    """Acrescenta, altera ou tira itens, um a um, sem mexer nos outros."""
    lista = list(arr(dono.get(campo)))
    n0, novos, mud, rem = len(lista), 0, 0, 0
    if com_ids(campo):
        dono[campo] = lista
        numerar(dono, campo, "acao" if campo == "tarefas" else "texto")
        lista = dono[campo]
    for x in arr(itens):
        i, obj = achar(lista, x, com_ids(campo)), isinstance(x, dict)
        if obj and x.get("remover"):
            if i < 0:
                R.avisos.append(f"{onde}: “{rot_lista(x)}” não encontrado para tirar.")
            else:
                lista.pop(i)
                rem += 1
            continue
        if i > -1:
            y = simplificar(juntar_item(lista[i], x), campo)
            if obj and (x.get("apos") is not None or x.get("antes") is not None):
                lista.pop(i)
                por_na_lista(lista, y, x, onde, R)
                mud += 1
            elif y == lista[i]:
                R.sem_mudanca += 1
            else:
                lista[i] = y
                mud += 1
            continue
        if obj and (x.get("novo") is not None or (com_ids(campo) and x.get("id") is not None and not tem_chave(x))):
            alvo = f"id {x['id']}" if x.get("id") is not None else f"“{rot_lista(x)}”"
            R.erros.append(f"{onde}: não encontrei o item {alvo} para alterar.")
            continue
        if com_ids(campo) and obj and x.get("id") is not None:
            R.avisos.append(f"{onde}: não há item com id {x['id']}; “{rot_lista(x)}” entrou como novo.")
        nv = novo_da_lista(x, campo)
        if com_ids(campo):
            nv["id"] = str(dono["_nid"])
            dono["_nid"] += 1
        por_na_lista(lista, nv, x, onde, R)
        novos += 1
    dono[campo] = lista
    if novos or mud or rem:
        R.reg("atualizar", "lista", f"{onde} · {n0} → {len(lista)} (" + ", ".join(
            t for t in (novos and f"{novos} novo(s)", mud and f"{mud} alterado(s)", rem and f"{rem} tirado(s)") if t) + ")")


def mesclar_item(dst, src, onde, b, R, pular=()):
    for k, v in src.items():
        if k in pular:
            continue
        if isinstance(dst.get(k), list) and dst[k] and (isinstance(v, list) or v is None):
            trocar_lista(dst, k, v or [], f"{onde}.{k}", b, R)
            if v is None and k != "tarefas":
                dst.pop(k, None)
        elif v is None:
            dst.pop(k, None)
        elif isinstance(v, dict) and isinstance(dst.get(k), dict):
            mesclar_item(dst[k], v, f"{onde}.{k}", b, R)
        else:
            dst[k] = copy.deepcopy(v)
    return dst


def mesclar_fundo(dst, src):
    for k, v in src.items():
        if v is None:
            dst.pop(k, None)
        elif isinstance(v, dict) and isinstance(dst.get(k), dict):
            mesclar_fundo(dst[k], v)
        else:
            dst[k] = copy.deepcopy(v)
    return dst


# ---------------------------------------------------------------- bloco de atualização
def chave_item(c, o, i=None):
    o = o if isinstance(o, (dict, list)) else {}
    if c == "glossario":
        return norm(o[0] if isinstance(o, list) else o.get("termo") or "").strip()
    if isinstance(o, list):
        return ""
    if c == "kpis":
        return norm(o.get("rotulo") or "").strip()
    if c == "sessoes":
        return f"{o.get('data') or ''}|{norm(o.get('titulo') or '').strip()}"
    if c == "indicadores" and not o.get("id"):
        return "n:" + norm(o.get("nome") or "").strip()
    if c == "oportunidades" and not o.get("id"):
        return "t:" + norm(o.get("titulo") or "").strip()
    if c == "perguntas" and not o.get("id") and i is not None:
        return f"q{i}"
    return str(o["id"]) if o.get("id") is not None else ""


def rotulo(o):
    if isinstance(o, list):
        return str(o[0])
    for c in ("titulo", "nome", "termo", "rotulo", "texto", "valor"):
        if o.get(c):
            return str(o[c])
    return ""


def cap(s):
    return s[:1].upper() + s[1:]


def campos_txt(it):
    k = [x for x in it if x not in ("id", "fluxo", "apos", "antes")]
    return f" ({', '.join(k[:6])}{'…' if len(k) > 6 else ''})" if k else ""


def novo_mapa(projeto):
    return {"meta": {"projeto": projeto, "titulo": "Mapeamento AS IS", "versao": 1, "data": hoje_iso(),
                     "status": "Rascunho · em mapeamento", "area": "", "responsavel": "", "manchete": "", "resumo": "",
                     "proximo_marco": {"titulo": "", "data": "", "quem_decide": ""}},
            "kpis": [], "contexto": {}, "pessoas": [], "sessoes": [], "macro": [], "realimentacao": "", "personas": [],
            "fluxos": [], "sistemas": [], "regras": [], "indicadores": [], "oportunidades": [], "perguntas": [],
            "glossario": [], "fontes": []}


def achar_etapa(d, ident):
    for f in arr(d.get("fluxos")):
        for i, s in enumerate(arr(f.get("etapas"))):
            if isinstance(s, dict) and s.get("id") == ident:
                return f, i
    return None


def achar_fluxo(d, ident):
    return next((f for f in arr(d.get("fluxos")) if f.get("id") == ident), None)


def posicionar(f, s, it, R):
    etapas, ref, i = f["etapas"], it.get("apos") or it.get("antes"), -1
    if ref == "inicio":
        p = 0
    elif ref:
        i = next((j for j, x in enumerate(etapas) if x.get("id") == ref), -1)
        if i < 0:
            R.avisos.append(f"Atividade {s['id']}: '{ref}' não encontrada no fluxo {f['id']}; colocada no fim.")
            p = len(etapas)
        else:
            p = i + 1 if it.get("apos") else i
    else:
        p = len(etapas)
    if any(eh_inteiro(x.get("col")) for x in etapas) and not eh_inteiro(it.get("col")):
        # abre uma coluna, para a atividade não cair em cima de outra no fluxo desenhado
        for j, x in enumerate(etapas):
            if not eh_inteiro(x.get("col")):
                x["col"] = j
        cols = [x["col"] for x in etapas]
        c = min(cols) if p == 0 else (etapas[i]["col"] + (1 if it.get("apos") else 0) if i > -1 else max(cols) + 1)
        for x in etapas:
            if x["col"] >= c:
                x["col"] += 1
        s["col"] = c
    etapas.insert(p, s)


def fechar_coluna(f, c):
    if not eh_inteiro(c) or any(x.get("col") == c for x in arr(f.get("etapas"))):
        return
    for x in arr(f.get("etapas")):
        if eh_inteiro(x.get("col")) and x["col"] > c:
            x["col"] -= 1


def garantir_raia(f, s, R):
    f["raias"] = arr(f.get("raias"))
    r = s.get("raia")
    if eh_inteiro(r):
        return
    if r is None or r == "":
        R.erros.append(f"Atividade {s['id']} sem raia (quem executa).")
    elif r not in f["raias"]:
        f["raias"].append(r)
        R.avisos.append(f"Raia '{r}' adicionada ao fluxo {f['id']}.")


def upsert_etapa(d, it, R, b):
    if not isinstance(it, dict) or not it.get("id"):
        R.erros.append("Atividade sem id: " + curto(json.dumps(it, ensure_ascii=False), 80))
        return
    ach, dest = achar_etapa(d, it["id"]), achar_fluxo(d, it["fluxo"]) if it.get("fluxo") else None
    if it.get("fluxo") and not dest:
        R.erros.append(f"Atividade {it['id']}: o fluxo '{it['fluxo']}' não existe (crie em upsert.fluxos).")
        return
    if ach:
        f, i = ach
        s, alvo = f["etapas"][i], dest or f
        antes = json.dumps(s, sort_keys=True)
        mesclar_item(s, it, s["id"], b, R, ("id", "fluxo", "apos", "antes"))
        if alvo is not f or it.get("apos") or it.get("antes"):
            f["etapas"].pop(i)
            if not eh_inteiro(it.get("col")):
                fechar_coluna(f, s.pop("col", None))
            alvo["etapas"] = arr(alvo.get("etapas"))
            posicionar(alvo, s, it, R)
            if alvo is not f:
                R.reg("mover", "atividade", f"{s['id']} · {s.get('titulo')} → {alvo['id']}")
        garantir_raia(alvo, s, R)
        if json.dumps(s, sort_keys=True) == antes and alvo is f and f["etapas"].index(s) == i:
            R.sem_mudanca += 1
            return
        R.reg("atualizar", "atividade", f"{s['id']} · {s.get('titulo') or ''}{campos_txt(it)}")
        return
    if not dest:
        R.erros.append(f"Atividade nova {it['id']} precisa do campo \"fluxo\" (id do fluxo).")
        return
    for f in arr(d.get("fluxos")):
        r = arr(f.get("removidos"))
        if any(isinstance(x, dict) and x.get("id") == it["id"] for x in r):
            f["removidos"] = [x for x in r if x.get("id") != it["id"]]
            R.avisos.append(f"Atividade {it['id']} estava em 'removidos' e foi restaurada.")
    n = {k: copy.deepcopy(v) for k, v in it.items() if v is not None and k not in ("fluxo", "apos", "antes")}
    for t in arr(n.get("tarefas")):
        if isinstance(t, dict):
            t.pop("id", None)
    numerar(n, "tarefas", "acao")
    if not n.get("titulo"):
        R.erros.append(f"Atividade {it['id']} sem título.")
    dest["etapas"] = arr(dest.get("etapas"))
    posicionar(dest, n, it, R)
    R.reg("criar", "atividade", f"{n['id']} · {n.get('titulo') or ''} ({dest['id']})")
    garantir_raia(dest, n, R)


def upsert_perguntas(d, it, idx, R):
    cp = {k: copy.deepcopy(v) for k, v in it.items() if k != "itens"}
    itens = it["itens"] if isinstance(it.get("itens"), list) else []
    if idx < 0:
        g = {k: v for k, v in cp.items() if v is not None}
        g["itens"] = []
        if not g.get("titulo"):
            R.erros.append(f"Grupo de perguntas {g['id']} sem título.")
        d["perguntas"].append(g)
        R.reg("criar", "grupo de perguntas", f"{g['id']} · {g.get('titulo') or ''}")
    else:
        g = d["perguntas"][idx]
        for k, v in cp.items():
            if v is None:
                g.pop(k, None)
            else:
                g[k] = v
        if len(cp) > 1:
            R.reg("atualizar", "grupo de perguntas", g["id"] + campos_txt(cp))
    numerar(g, "itens", "texto")
    for q in itens:
        q = {"texto": q} if isinstance(q, str) else q
        if not isinstance(q, dict) or (not q.get("texto") and q.get("id") is None):
            R.erros.append(f"Pergunta sem texto no grupo {g['id']}.")
            continue
        j = achar(g["itens"], {"texto": q["texto"]}, False) if q.get("texto") else -1
        if j < 0 and q.get("id") is not None:
            j = achar(g["itens"], {"id": q["id"], "texto": q.get("texto") or ""}, True)
        if j > -1:
            y = juntar_item(g["itens"][j], q)
            if y == g["itens"][j]:
                R.sem_mudanca += 1
                continue
            g["itens"][j] = y
            R.reg("responder" if q.get("resposta") else "atualizar", "pergunta",
                  curto(y["texto"], 90) + (" → " + curto(q["resposta"], 60) if q.get("resposta") else ""))
        elif not q.get("texto"):
            R.erros.append(f"Grupo {g['id']}: não há pergunta com id {q['id']}.")
        else:
            n = novo_da_lista(q, "itens")
            n["id"] = str(g["_nid"])
            g["_nid"] += 1
            g["itens"].append(n)
            R.reg("criar", "pergunta", curto(q["texto"], 90))


def remover_item(d, c, x, R):
    if c == "etapas":
        ident = x.get("id") if isinstance(x, dict) else x
        ach = achar_etapa(d, ident)
        if not ach:
            R.avisos.append(f"Atividade {ident} não encontrada para remover.")
            return
        f, i = ach
        s = f["etapas"].pop(i)
        fechar_coluna(f, s.get("col"))
        motivo = (x.get("motivo") if isinstance(x, dict) else None)
        f["removidos"] = arr(f.get("removidos"))
        f["removidos"].append({"id": s["id"], "titulo": s.get("titulo"), "motivo": motivo or "Retirada em " + data_br(hoje_iso())})
        for col in ("regras", "oportunidades"):
            for o in arr(d.get(col)):
                if isinstance(o.get("etapas"), list):
                    o["etapas"] = [e for e in o["etapas"] if e != ident]
        R.reg("remover", "atividade", f"{s['id']} · {s.get('titulo')}" + (f" — {motivo}" if motivo else ""))
        return
    if c == "perguntas" and isinstance(x, dict) and (x.get("texto") or (x.get("grupo") and x.get("id") is not None)):
        g = next((y for i, y in enumerate(arr(d.get("perguntas"))) if (y.get("id") or f"q{i}") == x.get("grupo")), None)
        if not g:
            R.avisos.append(f"Grupo de perguntas '{x.get('grupo')}' não encontrado.")
            return
        numerar(g, "itens", "texto")
        j = achar(g["itens"], x, True)
        if j < 0:
            R.avisos.append("Pergunta não encontrada: " + curto(x.get("texto") or f"id {x.get('id')}", 60))
        else:
            R.reg("remover", "pergunta", curto(g["itens"].pop(j)["texto"], 90))
        return
    if not isinstance(d.get(c), list):
        R.avisos.append(f"Coleção '{c}' desconhecida — remoção ignorada.")
        return
    k = chave_item(c, x) if isinstance(x, dict) else (norm(x).strip() if c in ("glossario", "kpis") else str(x))
    fica, saiu = [], None
    for i, o in enumerate(d[c]):
        if chave_item(c, o, i) == k:
            saiu = o
        else:
            fica.append(o)
    d[c] = fica
    if saiu is None:
        R.avisos.append(f"{cap(COL_NOME.get(c, c))} '{x if not isinstance(x, dict) else curto(json.dumps(x, ensure_ascii=False), 50)}' não encontrado para remover.")
        return
    R.reg("remover", COL_NOME.get(c, c), f"{k} · {rotulo(saiu)}")
    if c == "fluxos" and arr(saiu.get("etapas")):
        R.avisos.append(f"O fluxo removido tinha {len(saiu['etapas'])} atividade(s), que saem junto.")


def aplicar_bloco(base, b, R):
    """Aplica um bloco sobre uma cópia da base e devolve o mapa novo. Erros ficam em R e impedem a gravação."""
    d = normalizar_ids(copy.deepcopy(base))
    for k in b:
        if k not in CAMPOS_BLOCO:
            R.avisos.append(f"Campo '{k}' do bloco foi ignorado (use set, upsert, listas ou remover).")
    retrato = json.dumps({k: d.get(k) for k in COBERTO}, sort_keys=True)
    for k in ("set", "upsert", "listas", "remover"):
        if isinstance(b.get(k), dict) and "aceites" in b[k]:
            R.erros.append(f'{k}.aceites: o aceite do negócio só entra pelo campo "aceite" do bloco.')
    st, up, ls, rm = ({c: v for c, v in b[k].items() if c != "aceites"} if isinstance(b.get(k), dict) else {}
                      for k in ("set", "upsert", "listas", "remover"))
    for k, v in st.items():
        antes = json.dumps(d.get(k), sort_keys=True)
        if k in SET_OBJ and isinstance(v, dict):
            if not isinstance(d.get(k), dict):
                d[k] = {}
            if k == "validacao":
                mesclar_fundo(d[k], v)
            else:
                mesclar_item(d[k], v, k, b, R)
        elif v is None:
            d.pop(k, None)
        else:
            d[k] = copy.deepcopy(v)
        if json.dumps(d.get(k), sort_keys=True) == antes:
            R.sem_mudanca += 1
        else:
            R.reg("remover" if v is None else "atualizar", k, ", ".join(v) if isinstance(v, dict) else "")
    etapas = []
    for c in up:
        if c not in COL_ORDEM and not isinstance(d.get(c), list):
            R.avisos.append(f"Coleção '{c}' desconhecida — ignorada.")
    for c in COL_ORDEM + [c for c in up if c not in COL_ORDEM and isinstance(d.get(c), list)]:
        if c not in up:
            continue
        if c == "etapas":
            etapas += arr(up[c])
            continue
        d[c] = arr(d.get(c))
        for it in arr(up[c]):
            if c == "glossario" and isinstance(it, list):
                it = {"termo": it[0], "definicao": it[1]}
            if not isinstance(it, dict):
                R.erros.append(f"{cap(COL_NOME.get(c, c))}: item inválido ({curto(json.dumps(it, ensure_ascii=False), 60)})")
                continue
            k = chave_item(c, it)
            if not k or k == "|" or re.match(r"^[nt]:$", k):
                falta = {"glossario": "termo", "kpis": "rótulo", "sessoes": "data e título"}.get(c, "id")
                R.erros.append(f"{cap(COL_NOME.get(c, c))} sem {falta}: {curto(json.dumps(it, ensure_ascii=False), 80)}")
                continue
            if c == "fluxos" and isinstance(it.get("etapas"), list):
                etapas += [dict(s, fluxo=s.get("fluxo") or it["id"]) if isinstance(s, dict) else s for s in it["etapas"]]
                it = {a: v for a, v in it.items() if a != "etapas"}
            idx = next((i for i, x in enumerate(d[c]) if chave_item(c, x, i) == k), -1)
            if c == "perguntas":
                upsert_perguntas(d, it, idx, R)
                continue
            if idx > -1:
                x = d[c][idx]
                if isinstance(x, list):
                    x = d[c][idx] = {"termo": x[0], "definicao": x[1]}
                antes = json.dumps(x, sort_keys=True)
                mesclar_item(x, it, k, b, R, ("id",))
                if c == "fluxos":
                    x["raias"], x["etapas"] = arr(x.get("raias")), arr(x.get("etapas"))
                if json.dumps(x, sort_keys=True) == antes:
                    R.sem_mudanca += 1
                else:
                    R.reg("atualizar", COL_NOME.get(c, c), (f"{x['id']} · " if x.get("id") else "") + rotulo(x) + campos_txt(it))
            else:
                n = {a: copy.deepcopy(v) for a, v in it.items() if v is not None}
                if c == "fluxos":
                    n["raias"], n["etapas"] = arr(n.get("raias")), []
                d[c].append(n)
                R.reg("criar", COL_NOME.get(c, c), (f"{n['id']} · " if n.get("id") else "") + rotulo(n))
    for it in etapas:
        upsert_etapa(d, it, R, b)
    for c, v in ls.items():
        if c in SET_OBJ:
            if isinstance(v, dict):
                if not isinstance(d.get(c), dict):
                    d[c] = {}
                for k in v:
                    editar_lista(d[c], k, v[k], f"{c}.{k}", R)
            continue
        if c != "etapas" and not isinstance(d.get(c), list):
            R.avisos.append(f"Coleção '{c}' desconhecida em \"listas\": ignorada.")
            continue
        for it in arr(v):
            if not isinstance(it, dict):
                R.erros.append(f"listas.{c}: item inválido.")
                continue
            k = chave_item(c, it)
            if c == "etapas":
                a = achar_etapa(d, it.get("id"))
                x = a[0]["etapas"][a[1]] if a else None
            else:
                x = next((y for i, y in enumerate(d[c]) if chave_item(c, y, i) == k), None)
            if x is None:
                R.erros.append(f"listas.{c}: '{it.get('id') or k}' não existe no mapa.")
                continue
            for f in it:
                if f == "id" or (c == "sessoes" and f in ("data", "titulo")) or (c == "glossario" and f == "termo"):
                    continue
                if not isinstance(it[f], list) or (x.get(f) is not None and not isinstance(x[f], list)) or (c == "fluxos" and f in ("etapas", "removidos")):
                    R.erros.append(f"listas.{c} {it.get('id') or k}: '{f}' não é uma lista editável (use upsert).")
                    continue
                editar_lista(x, f, it[f], f"{it.get('id') or k}.{f}", R)
    for c, v in rm.items():
        for x in arr(v):
            remover_item(d, c, x, R)
    if not (isinstance(st.get("meta"), dict) and st["meta"].get("data")):
        d["meta"]["data"] = hoje_iso()
    if json.dumps({k: d.get(k) for k in COBERTO}, sort_keys=True) != retrato:
        for a in arr(d.get("aceites")):
            if not a.get("mudou"):
                a["mudou"] = hoje_iso()
                R.avisos.append(f"O processo mudou depois do aceite de {a.get('quem')}: ele não vale mais para este mapa.")
    if b.get("aceite") is not None:
        registrar_aceite(d, b["aceite"], R)
    return d


def aceite_vigente(d):
    return next((a for a in reversed(arr(d.get("aceites"))) if isinstance(a, dict) and not a.get("mudou")), None)


def registrar_aceite(d, x, R):
    """O aceite tem nome, data e a versão aceita. Com critério em aberto, só passa com as ressalvas do negócio."""
    quem = str(x.get("quem") or "").strip() if isinstance(x, dict) else ""
    if not quem:
        R.erros.append('aceite: falta "quem", a pessoa do negócio que aceitou o mapa.')
        return
    lista = arr(d.get("aceites"))
    if x.get("retirar"):
        d["aceites"] = [a for a in lista if a.get("mudou") or norm(a.get("quem")) != norm(quem)]
        if len(d["aceites"]) == len(lista):
            R.avisos.append(f"Não há aceite de {quem} para retirar.")
        else:
            R.reg("remover", "aceite", quem)
        return
    if R.erros:
        return
    abertos = [c["titulo"] for c in calcular_pendencias(d)["prontidao"]["criterios"] if not c["ok"] and c["id"] != "aceite"]
    if abertos and not x.get("ressalvas"):
        R.erros.append(f"aceite: {len(abertos)} critério(s) em aberto ({'; '.join(abertos)}). Para aceitar assim mesmo, escreva em "
                       '"ressalvas" o que o negócio aceitou deixar em aberto.')
        return
    a = {"quem": quem, "data": x.get("data") or hoje_iso(), "versao": d["meta"].get("versao") or 1}
    for k in ("papel", "ressalvas"):
        if x.get(k):
            a[k] = x[k]
    if abertos:
        a["em_aberto"] = abertos
    d["aceites"] = [y for y in lista if y.get("mudou") or norm(y.get("quem")) != norm(quem)] + [a]
    R.reg("registrar", "aceite", f"{quem} · v{a['versao']}" + (" · com ressalvas" if x.get("ressalvas") else ""))


# ---------------------------------------------------------------- atividade crítica e medidas
MEDIDAS = [("execucao", "tempo de execução", "esforco"), ("espera", "tempo de espera", ""), ("volume", "volume", "volume")]


def critica_de(s):
    """"sim", "nao", "sugerida" ou "". Dor de impacto alto já sugere; "sim" e "nao" só valem com o nome de quem confirmou."""
    if (s.get("status") or "doc") in ("gap", "fut"):
        return ""
    v = valor_critica(s)
    if v in ("sim", "nao") and s.get("critica_quem"):
        return v
    alta = any(isinstance(x, dict) and norm(x.get("impacto")) == "alto" for x in arr(s.get("dores")))
    return "sugerida" if v in ("sim", "sugerida") or alta else ""


def valor_critica(s):
    v = s.get("critica")
    return "sim" if v is True else "nao" if v is False else norm(v).strip()


def base_medida(x):
    b = re.sub(r"[_\s]+", " ", norm(x)).strip()
    return {"medida": "medido", "estimada": "estimado", "nao sabemos": "nao_sabemos", "nao sei": "nao_sabemos"}.get(b, b)


def medida_de(s, k):
    """{valor, base, fonte} de uma medida. Mapas antigos têm só o texto em esforco e volume, sem a base."""
    m = s.get("medidas") if isinstance(s.get("medidas"), dict) else {}
    x = m.get(k)
    if x in (None, "", {}):
        x = s.get(next(c for n, _, c in MEDIDAS if n == k))
    x = x if isinstance(x, dict) else {"valor": x}
    v = x.get("valor")
    return {"valor": "" if v is None else str(v).strip(), "base": base_medida(x.get("base")), "fonte": x.get("fonte") or ""}


def falta_medida(s, k):
    nome, m = next(r for n, r, _ in MEDIDAS if n == k), medida_de(s, k)
    if m["base"] == "nao_sabemos":
        return ""
    if not m["valor"]:
        return nome
    if m["base"] not in ("medido", "estimado"):
        return f"{nome} (medido ou estimado?)"
    return f"fonte do {nome}" if m["base"] == "medido" and not m["fonte"] else ""


def texto_dor(x):
    return str(x.get("texto") or "") if isinstance(x, dict) else str(x)


def validar_mapa(d, R):
    """Mesmas conferências do HTML: ids repetidos, nomes, raias e referências."""
    if not isinstance(d.get("meta"), dict) or not d["meta"].get("projeto"):
        R.erros.append("meta.projeto é obrigatório.")
        return
    v = re.match(r"\s*(\d+)", str(d["meta"].get("versao") or ""))
    d["meta"]["versao"] = int(v[1]) if v and int(v[1]) > 0 else 1
    ids = {}

    def reg(ns, ident, onde):
        if ident is None or ident == "":
            R.erros.append(cap(onde) + " sem id.")
        elif (ns, ident) in ids:
            R.erros.append(f"ID repetido '{ident}' ({onde} e {ids[ns, ident]}).")
        else:
            ids[ns, ident] = onde
    for c, r in (("personas", "persona"), ("pessoas", "pessoa"), ("sistemas", "ferramenta")):
        for p in arr(d.get(c)):
            reg("ator", p.get("id"), f"{r} {p.get('nome') or ''}")
            if not p.get("nome"):
                R.erros.append(f"{cap(r)} {p.get('id')} sem nome.")
    regras = set()
    for r in arr(d.get("regras")):
        reg("regra", r.get("id"), "regra")
        regras.add(r.get("id"))
        if not r.get("titulo"):
            R.erros.append(f"Regra {r.get('id')} sem título.")
    for f in arr(d.get("fluxos")):
        reg("fluxo", f.get("id"), "fluxo")
        if not f.get("nome"):
            R.erros.append(f"Fluxo {f.get('id')} sem nome.")
        raias = arr(f.get("raias"))
        for s in arr(f.get("etapas")):
            reg("etapa", s.get("id"), f"atividade em {f.get('id')}")
            if not s.get("titulo"):
                R.erros.append(f"Atividade {s.get('id')} sem título.")
            r = s.get("raia")
            if not (0 <= r < len(raias) if eh_inteiro(r) else r in raias):
                R.erros.append(f"Atividade {s.get('id')}: a raia '{r}' não está nas raias do fluxo {f.get('id')}.")
            if valor_critica(s) not in ("", "sim", "nao", "sugerida"):
                R.erros.append(f"Atividade {s.get('id')}: \"critica\" é sim, nao ou sugerida.")
            elif valor_critica(s) in ("sim", "nao") and not s.get("critica_quem"):
                R.avisos.append(f"Atividade {s.get('id')}: sem \"critica_quem\" (quem do negócio confirmou), \"critica\" não vale como confirmação.")
            md = s.get("medidas")
            if md is not None and not isinstance(md, dict):
                R.erros.append(f"Atividade {s.get('id')}: \"medidas\" é um objeto com execucao, espera e volume.")
            for k in md if isinstance(md, dict) else ():
                if k not in [n for n, _, _ in MEDIDAS]:
                    R.erros.append(f"Atividade {s.get('id')}: a medida '{k}' não existe (use execucao, espera e volume).")
                elif medida_de(s, k)["base"] not in ("", "medido", "estimado", "nao_sabemos"):
                    R.erros.append(f"Atividade {s.get('id')}: a \"base\" de {k} é medido, estimado ou nao_sabemos.")
            for x in arr(s.get("regras")):
                if x not in regras:
                    R.avisos.append(f"Atividade {s['id']} cita a regra '{x}', que não existe.")
        for s in arr(f.get("removidos")):
            reg("etapa", s.get("id"), f"atividade removida em {f.get('id')}")
    for i, g in enumerate(arr(d.get("perguntas"))):
        reg("perg", g.get("id") or f"q{i}", "grupo de perguntas")
    personas = {p.get("id") for p in arr(d.get("personas"))}
    for p in arr(d.get("pessoas")):
        if p.get("persona") and p["persona"] not in personas:
            R.avisos.append(f"Pessoa {p['id']} aponta para a persona '{p['persona']}', que não existe.")
    for m in arr(d.get("macro")):
        if m.get("fluxo") and not achar_fluxo(d, m["fluxo"]):
            R.avisos.append(f"Macroetapa {m.get('id')} aponta para o fluxo '{m['fluxo']}', que não existe.")
    if d["meta"].get("etapa") in ("validado", "handoff") and not aceite_vigente(d):
        R.avisos.append(f"A etapa \"{d['meta']['etapa']}\" só vale com o aceite do negócio: até lá, o mapa segue em validação.")

    R.avisos += avisos_visao(d)


# ---------------------------------------------------------------- Visão geral: para quem nunca ouviu falar do projeto
TOPO_VALOR, TOPO_ROTULO, TEXTO_VISAO = 16, 60, 380
SIGLAS_COMUNS = {"OK", "BR", "SP", "RJ", "EUA", "PDF", "CPF", "CNPJ", "TV"}
OBJ_MAPEAMENTO = r"^(mapear|entender|levantar|documentar|quantificar|validar|identificar|diagnosticar) |as is|to be|discovery|mapeamento"


def cabe_no_topo(k):
    """Número de destaque: curto, com um algarismo e um rótulo de uma linha. A fonte e as ressalvas têm campo próprio."""
    v, r = str(k.get("valor") or "").strip(), str(k.get("rotulo") or "").strip()
    return k.get("destaque") is not False and bool(re.search(r"[0-9]", v)) and len(v) <= TOPO_VALOR and len(r) <= TOPO_ROTULO


def destaques(d):
    """Os até 4 números do topo; os demais ficam em Dados & regras, com a fonte."""
    ks = [k for k in arr(d.get("kpis")) if isinstance(k, dict) and cabe_no_topo(k)]
    return ([k for k in ks if k.get("destaque") is True] + [k for k in ks if k.get("destaque") is not True])[:4]


def siglas(textos):
    out = []
    for t in textos:
        t = str(t or "")
        for x in re.split(r"[^A-Za-zÀ-ÿ0-9]+", t):
            if re.search(r"^[A-Z][A-Z0-9]{1,5}$", x) and x not in SIGLAS_COMUNS and f"({x})" not in t and x not in out:
                out.append(x)
    return out


def avisos_visao(d):
    """O que, na Visão geral, um leitor de fora não entenderia. São avisos: não impedem a gravação."""
    m, c, out = d.get("meta") or {}, d.get("contexto") if isinstance(d.get("contexto"), dict) else {}, []
    fora = [k for k in arr(d.get("kpis")) if isinstance(k, dict) and k.get("destaque") is not False and not cabe_no_topo(k)]
    if fora:
        out.append(f"Visão geral: {len(fora)} número(s) fora do topo ({'; '.join(curto(k.get('rotulo'), 40) for k in fora[:4])}). Em \"valor\" vai só o "
                   f"número (até {TOPO_VALOR} caracteres), em \"rotulo\" o que ele é, em palavras comuns; fonte e ressalvas vão em \"fonte\" e \"detalhe\".")
    textos = [m.get("manchete"), m.get("resumo"), c.get("descricao"), c.get("problema"), c.get("por_que_agora")] + arr(c.get("objetivos"))
    textos += [x for k in destaques(d) for x in (k.get("valor"), k.get("rotulo"))]
    textos += [x for y in arr(d.get("macro")) for x in (y.get("titulo"), y.get("descricao"))]
    sg = siglas(textos)
    if sg:
        out.append(f"Visão geral: siglas que quem é de fora não conhece ({', '.join(sg[:8])}). Troque por palavras comuns; a sigla fica no glossário.")
    ob = [x for x in arr(c.get("objetivos")) if re.search(OBJ_MAPEAMENTO, norm(texto_dor(x)))]
    if ob:
        out.append(f"Visão geral: \"{curto(texto_dor(ob[0]), 60)}\" parece objetivo do mapeamento. Em \"objetivos\" vai o que o processo precisa entregar ao negócio.")
    longos = [r for k, r in (("descricao", "descrição"), ("problema", "problema"), ("por_que_agora", "por que agora")) if len(str(c.get(k) or "")) > TEXTO_VISAO]
    if longos:
        out.append(f"Visão geral: texto longo ({', '.join(longos)}). Até {TEXTO_VISAO} caracteres; o detalhe vai para as atividades.")
    if c.get("descricao") and not m.get("resumo"):
        out.append("Visão geral: falta \"meta.resumo\", uma ou duas frases que expliquem o tema a quem nunca ouviu falar dele.")
    return out


def simular(base, bloco):
    """(mapa novo, Resultado). Grave só se não houver erros."""
    R = Resultado()
    d = aplicar_bloco(base, bloco, R)
    validar_mapa(d, R)
    R.erros = list(dict.fromkeys(R.erros))
    return d, R

# ==== produto/mapeador-as-is/codigo/mapa_pendencias.py
# ---------------------------------------------------------------- o que falta, e com quem (igual ao calcPend do HTML)
import math

ETAPAS = [("preparacao", "Preparação"), ("entrevistas", "Entrevistas"), ("validacao", "Validação com o negócio"),
          ("validado", "Mapa aceito"), ("handoff", "Início da próxima fase")]
MARCO_PADRAO = {"preparacao": "Primeiras entrevistas", "entrevistas": "Reunião para validar o mapa",
                "validacao": "Aceite do mapa pelo negócio", "validado": "Início da próxima fase",
                "handoff": "Mapeamento concluído"}
MIN_PAUTA = {"contexto": (20, 10), "macro": (15, 8), "persona": (10, 5), "atividade": (10, 5), "sistema": (4, 2),
             "regra": (5, 3)}


def raia_de(f, s):
    r, raias = s.get("raia"), arr(f.get("raias"))
    return raias[r] if eh_inteiro(r) and 0 <= r < len(raias) else r


def etapa_atual(d, pront):
    """Só o aceite do negócio leva a "validado". Sem ele, a etapa escrita à mão vale até "validacao"."""
    etapa = (d.get("meta") or {}).get("etapa")
    if pront["aceite"]:
        return "handoff" if etapa == "handoff" else "validado"
    if etapa in ("entrevistas", "validacao"):
        return etapa
    if etapa in ("validado", "handoff"):
        return "validacao"
    if not arr(d.get("fluxos")):
        return "preparacao"
    if pront["pronto"] or arr(d.get("aceites")) or any(not s.get("planejada") and "valid" in norm(s.get("tipo") or "") for s in arr(d.get("sessoes"))):
        return "validacao"
    return "entrevistas"


def conflitos_abertos(d):
    """Os conflitos da lista "Para revisar" que o time ainda não resolveu no mapa."""
    v = d.get("validacao")
    etapas = {s.get("id"): s for f in arr(d.get("fluxos")) for s in arr(f.get("etapas"))}
    regras = {r.get("id"): r for r in arr(d.get("regras"))}
    out = []
    for x in arr(v.get("revisar")) if isinstance(v, dict) else []:
        t = texto_dor(x)
        if not t.startswith("CONFLITO"):
            continue
        m = re.match(r"CONFLITO · (\S+) \[([^\]]+)\]", t)
        tipo, (a, _, b) = m[1] if m else "", (m[2] if m else "").partition("#")
        if tipo == "Atividade":
            aberto = (etapas.get(a) or {}).get("status") == "val"
        elif tipo == "Tarefa":
            aberto = any(str(y.get("id")) == b and y.get("verificar") for y in arr((etapas.get(a) or {}).get("tarefas")))
        elif tipo == "Regra":
            aberto = (regras.get(a) or {}).get("status") == "val"
        elif tipo == "Pergunta":
            aberto = any(g.get("id") == a and str(it.get("id")) == b and not it.get("resposta")
                         for g in arr(d.get("perguntas")) for it in arr(g.get("itens")))
        else:
            aberto = True
        if aberto:
            out.append(curto(t[len("CONFLITO · "):], 110))
    return out


def calcular_prontidao(d, falta):
    """O critério de saída, num lugar só: o que precisa estar no mapa para o negócio dar o aceite. O agente mostra; quem
    aceita é uma pessoa, e pode aceitar com ressalvas."""
    asis = [s for f in arr(d.get("fluxos")) for s in arr(f.get("etapas")) if (s.get("status") or "doc") not in ("gap", "fut")]
    crit = [s for s in asis if critica_de(s) in ("sim", "sugerida")]
    ids, sem = {s.get("id") for s in crit}, [] if crit else ["defina primeiro as atividades críticas"]
    C = []

    def criterio(ident, titulo, faltam, nota=""):
        C.append({"id": ident, "titulo": titulo, "ok": not faltam, "faltam": faltam, "nota": nota})

    def nome(s):
        return f"{curto(s.get('titulo'), 60)} [{s.get('id')}]"
    criterio("contexto", "Contexto, problema, objetivos e escopo", falta.get(("contexto", "contexto"), []))
    criterio("e2e", "Processo mapeado de ponta a ponta", falta.get(("macro", "e2e"), []))
    sug, soltas = [s for s in crit if critica_de(s) == "sugerida"], sum(critica_de(s) == "" for s in asis)
    criterio("criticas", "Atividades críticas confirmadas pelo negócio",
             ["confirmar: " + nome(s) for s in sug] or ([] if crit else ["nenhuma atividade crítica definida"]),
             f"{len(crit) - len(sug)} confirmada(s)" + (f"; {soltas} atividade(s) sem avaliação" if soltas else ""))
    criterio("validadas", "Atividades críticas validadas por quem executa", sem + [nome(s) for s in crit if s.get("status") != "ok"])
    med = [(s, [x for x in (falta_medida(s, k) for k, _, _ in MEDIDAS) if x]) for s in crit]
    ns = sum(medida_de(s, k)["base"] == "nao_sabemos" for s in crit for k, _, _ in MEDIDAS)
    criterio("medidas", "Execução, espera e volume das críticas", sem + [f"{nome(s)}: {', '.join(x)}" for s, x in med if x],
             f"{ns} resposta(s) “não sabemos”" if ns else "")
    dor = [f"{nome(s)}: {', '.join(x)}" for s, x in ((s, falta_dor(s)) for s in crit) if x]
    criterio("dores", "Dores das críticas com impacto e causa",
             sem + (dor or ([] if any(arr(s.get("dores")) for s in asis) else ["nenhuma dor registrada nas atividades"])))
    citadas = {r for s in crit for r in arr(s.get("regras"))}
    regras = [r for r in arr(d.get("regras")) if r.get("id") in citadas or ids & set(arr(r.get("etapas")))]
    criterio("regras", "Regras das críticas descritas, com dono e validadas",
             sem + [f"{r['id']}: {', '.join(falta['regra', r['id']])}" for r in regras if falta.get(("regra", r["id"]))],
             "" if regras or sem else "nenhuma regra ligada às críticas")
    usados = list(dict.fromkeys(x for s in crit for x in arr(s.get("sistemas"))))
    cad = {x["id"]: x for x in arr(d.get("sistemas"))}
    criterio("dados", "Dados e ferramentas das críticas com dono e atualização",
             sem + [f"{x}: não está em Dados & ferramentas" if x not in cad else f"{cad[x].get('nome')}: {', '.join(falta['sistema', x])}"
                    for x in usados if x not in cad or falta.get(("sistema", x))])
    criterio("perguntas", "Nenhuma pergunta bloqueante em aberto",
             [curto(it.get("texto"), 110) for g in arr(d.get("perguntas")) for it in arr(g.get("itens")) if it.get("bloqueia") and not it.get("resposta")])
    criterio("conflitos", "Nenhum voto diferente sem decisão", conflitos_abertos(d))
    ac, todos = aceite_vigente(d), arr(d.get("aceites"))
    criterio("aceite", "Aceite do negócio, com nome, data e versão",
             [] if ac else [f"o processo mudou depois do aceite de {todos[-1].get('quem')} (v{todos[-1].get('versao')})"] if todos
             else ["ninguém do negócio deu o aceite"],
             f"{ac['quem']}, em {data_br(ac.get('data'))}, na v{ac.get('versao')}" + (" · com ressalvas" if ac.get("ressalvas") else "") if ac else "")
    return {"criterios": C, "atendidos": sum(c["ok"] for c in C), "total": len(C),
            "pronto": all(c["ok"] for c in C if c["id"] != "aceite"), "aceite": ac}


def falta_dor(s):
    """Nas críticas, toda dor tem impacto, e a de impacto alto tem a causa."""
    ds = [x if isinstance(x, dict) else {} for x in arr(s.get("dores"))]
    return (["impacto da dor"] if any(not x.get("impacto") for x in ds) else []) \
        + (["causa da dor"] if any(norm(x.get("impacto")) == "alto" and not x.get("causa") for x in ds) else [])


def participou(nome, s):
    t = norm(" | ".join(map(str, arr(s.get("participantes")))))
    return re.search(r"(^|[^\w])" + re.escape(norm(nome)) + r"(?!\w)", t) is not None


def calcular_pendencias(d):
    meta = d.get("meta") or {}
    personas = {p["id"]: p for p in arr(d.get("personas")) if isinstance(p, dict) and p.get("id")}
    pessoas = [p for p in arr(d.get("pessoas")) if isinstance(p, dict) and p.get("id")]
    pes, blocos = {p["id"]: p for p in pessoas}, {}

    def dono(x):
        if x in pes and pes[x].get("persona") in personas:
            return pes[x]["persona"]
        return x if x is not None and (x in personas or x in pes) else "_pm"

    def bloco(ch):
        if ch not in personas and ch not in pes:
            ch = "_pm"
        if ch not in blocos:
            if ch in personas:
                p = personas[ch]
                b = {"tipo": "persona", "nome": p.get("nome"), "pessoas": [x.get("nome") for x in pessoas if x.get("persona") == ch]}
            elif ch in pes:
                b = {"tipo": "pessoa", "nome": pes[ch].get("nome"), "pessoas": [pes[ch].get("nome")]}
            else:
                b = {"tipo": "pm", "nome": meta.get("responsavel") or "PM do discovery", "pessoas": []}
            blocos[ch] = dict(b, id=ch, itens=[], perguntas=[])
        return blocos[ch]

    def tile(ch, tipo, ref, titulo, checks, grupo=""):
        falta = [r for ok, r in checks if not ok]
        x = {"tipo": tipo, "ref": ref, "titulo": titulo, "grupo": grupo, "falta": falta,
             "estado": "ok" if not falta else "vazio" if len(falta) == len(checks) else "parcial"}
        bloco(ch)["itens"].append(x)
        return x

    sponsor = next((p["id"] for p in pessoas if norm(p.get("papel") or "") in ("sponsor", "business owner", "patrocinador")), "_pm")
    c = d.get("contexto") or {}
    tile(dono(sponsor), "contexto", "contexto", "Contexto e objetivos", [
        (c.get("descricao"), "como funciona hoje"), (c.get("problema"), "problema"), (arr(c.get("objetivos")), "objetivos"),
        (arr(c.get("escopo_dentro")) or arr(c.get("escopo_fora")), "escopo"), (arr(c.get("metricas")) or arr(d.get("kpis")), "métricas")])
    tile(dono(sponsor), "macro", "e2e", "Visão E2E", [
        (len(arr(d.get("macro"))) >= 3 or len(arr(d.get("fluxos"))) >= 2, "macroetapas"), (arr(d.get("fluxos")), "fluxos detalhados")])

    def por_rotulo(x):
        n = norm(x).strip()
        return next((p["id"] for p in pessoas if n and n in (norm(p.get("nome") or ""), norm(p.get("cargo") or ""))), None)

    com_dor, passo_dono = set(), {}
    for f in arr(d.get("fluxos")):
        for i, s in enumerate(arr(f.get("etapas"))):
            r = passo_dono[s["id"]] = raia_de(f, s)
            own = r if r in personas else (por_rotulo(r) or next((x for x in arr(s.get("participantes")) if x in personas), "_pm"))
            if arr(s.get("dores")):
                com_dor.add(own)
            st = s.get("status") or "doc"
            checks, crit = [(s.get("descricao"), "descrição")], critica_de(s)
            if st not in ("gap", "fut"):
                checks += [(s.get("frequencia"), "frequência"), (arr(s.get("sistemas")), "sistema"),
                           (len(arr(s.get("tarefas"))) >= 2, "tarefas"),
                           (arr(s.get("entradas")) or arr(s.get("saidas")), "entradas/saídas")]
            basicos = any(not ok for ok, _ in checks)
            med = [falta_medida(s, k) for k, _, _ in MEDIDAS] if crit in ("sim", "sugerida") else []
            checks += [(not x, x) for x in med]
            if med:
                checks += [(not x, x) for x in falta_dor(s)] + [(crit == "sim", "confirmar se é crítica")]
            if st not in ("gap", "fut"):
                checks.append((st == "ok", "validação"))
            x = tile(dono(own), "atividade", s["id"], f"{i + 1}. {s.get('titulo')}", checks, f.get("nome"))
            x["detalhar"], x["medir"] = basicos, any(med)
    for pid, p in personas.items():
        tile(pid, "persona", pid, str(p.get("nome")), [
            (p.get("descricao"), "quem é"), (arr(p.get("objetivos")), "objetivos"), (arr(p.get("dores")) or pid in com_dor, "dores"),
            (arr(p.get("ferramentas")), "ferramentas"), (p.get("rotina"), "rotina")], "Perfil da persona")
    for s in arr(d.get("sistemas")):
        tile(dono(s.get("responde")), "sistema", s["id"], str(s.get("nome")), [
            (s.get("descricao"), "para que serve"), (s.get("dono"), "dono"), (s.get("atualizacao"), "atualização")], "Ferramenta / dado")
    for r in arr(d.get("regras")):
        own = r.get("responde") or next((passo_dono.get(x) for x in arr(r.get("etapas")) if passo_dono.get(x) in personas), "_pm")
        tile(dono(own), "regra", r["id"], f"{r['id']}: {r.get('titulo')}", [
            (r.get("descricao") or r.get("formula"), "descrição/fórmula"), (r.get("dono"), "dono"), (r.get("status") == "ok", "validação")],
            "Regra de negócio")
    for g in arr(d.get("perguntas")):
        for it in arr(g.get("itens")):
            if not it.get("resposta"):
                bloco(dono(it.get("quem") or g.get("quem")))["perguntas"].append(
                    {"id": f"{g['id']}#{it['id']}", "texto": it.get("texto"), "bloqueia": bool(it.get("bloqueia"))})
    sess, pauta = [s for s in arr(d.get("sessoes")) if not s.get("planejada")], []
    for b in blocos.values():
        nomes = [n for n in b["pessoas"] if n]
        datas = sorted(s["data"] for s in sess if s.get("data") and any(participou(n, s) for n in nomes))
        b["ultima"] = datas[-1] if datas else None
        b["entrevistado"] = bool(datas) if nomes else None
        b["bloqueia"] = sum(q["bloqueia"] for q in b["perguntas"])
        ab = [x for x in b["itens"] if x["estado"] != "ok"]
        if not ab and not b["perguntas"]:
            continue
        mins = sum(2 if x["falta"] == ["validação"] else MIN_PAUTA[x["tipo"]][0 if x["estado"] == "vazio" else 1]
                   + (3 if x.get("medir") else 0) for x in ab)
        mins = max(15, math.ceil((mins + 3 * len(b["perguntas"])) / 15) * 15)
        completar = sum(bool(x.get("detalhar")) for x in ab)
        validar = sum("validação" in x["falta"] for x in ab)
        medir, confirmar = sum(bool(x.get("medir")) for x in ab), sum("confirmar se é crítica" in x["falta"] for x in ab)
        obj = [f"detalhar {completar} atividade(s)"] if completar else []
        obj += [f"medir {medir} atividade(s) crítica(s)"] if medir else []
        obj += [f"confirmar {confirmar} atividade(s) como crítica(s)"] if confirmar else []
        obj += [f"validar {validar} item(ns)"] if validar else []
        obj += [t for k, t in (("persona", "completar o perfil"), ("contexto", "fechar contexto e objetivos"),
                               ("macro", "fechar a visão E2E")) if any(x["tipo"] == k for x in ab)]
        ns = sum(x["tipo"] == "sistema" for x in ab)
        obj += [f"completar {ns} ferramenta(s)"] if ns else []
        obj += [f"responder {len(b['perguntas'])} pergunta(s)"] if b["perguntas"] else []
        pauta.append(dict(b, abertos=ab, minutos=mins, objetivos=obj, vazios=sum(x["estado"] == "vazio" for x in ab)))
    pauta.sort(key=lambda b: (b["id"] == "_pm", -b["bloqueia"], b["entrevistado"] is not False, -b["vazios"], -b["minutos"]))
    marco = {k: v for k, v in (meta.get("proximo_marco") or {}).items() if v} if isinstance(meta.get("proximo_marco"), dict) else {}
    tiles = [x for b in blocos.values() for x in b["itens"]]
    falta = {(x["tipo"], x["ref"]): x["falta"] for x in tiles if x["falta"]}
    pront = calcular_prontidao(d, falta)
    et = etapa_atual(d, pront)
    marco.setdefault("titulo", MARCO_PADRAO[et])
    perg = [q for b in blocos.values() for q in b["perguntas"]]
    return {"etapa": et, "marco": marco, "blocos": blocos, "pauta": pauta, "completos": sum(x["estado"] == "ok" for x in tiles),
            "total": len(tiles), "perguntas": len(perg), "bloqueia": sum(q["bloqueia"] for q in perg),
            "falta": falta, "prontidao": pront}

# ==== produto/mapeador-as-is/codigo/mapa_validacao.py
# ---------------------------------------------------------------- validações do time (bloco "map-state" do HTML)
# v[k]: voto principal {s, a, t} · c[k]: votos das outras pessoas · n[k]: comentário · q: pergunta respondida ·
# s: sugestões · ses: sessões. Votos diferentes no mesmo item são conflito: ninguém vence sozinho.
VAL = {"ok": ("✓", "Confirmo"), "ajustar": ("✎", "Ajustar"), "nao": ("✕", "Não acontece"), "naosei": ("?", "Não sei")}
RE_SESSAO = re.compile(r"\s*\(sess[aã]o com (.+)\)\s*$")


def estado0(o):
    o = copy.deepcopy(o) if isinstance(o, dict) else {}
    for k in ("q", "n", "v", "c"):
        o[k] = o[k] if isinstance(o.get(k), dict) else {}
    for k in ("s", "ses"):
        o[k] = [x for x in o[k] if isinstance(x, dict)] if isinstance(o.get(k), list) else []
    return o


def tem_dados(o):
    return bool(o["q"] or o["v"] or o["s"] or any(o["n"].values()))


def quem_votou(a):
    m = RE_SESSAO.search(str(a or ""))
    return norm(m[1] if m else a).strip() or "?"


def votos_de(o, k):
    v = o["v"].get(k)
    out = [{"s": v["s"], "a": v.get("a") or "", "t": v.get("t") or 0, "n": str(o["n"].get(k) or "").strip()}] \
        if isinstance(v, dict) and v.get("s") in VAL else []
    return out + [x for x in arr(o["c"].get(k)) if isinstance(x, dict) and x.get("s") in VAL]


def em_conflito(o, k):
    return len({x["s"] for x in votos_de(o, k)}) > 1


def votos_txt(votos):
    return "; ".join(f"{x.get('a') or 'sem nome'}: {VAL[x['s']][0]} {VAL[x['s']][1]}" + (f" — {x['n']}" if x.get("n") else "") for x in votos)


def junta_nota(x, y, ax, ay):
    x, y = str(x or "").strip(), str(y or "").strip()
    if not y or y in x:
        return x
    if not x or x in y:
        return y
    return (f"{ax}: " if ax else "") + x + "\n" + (f"{ay}: " if ay else "") + y


def juntar_estados(base, other):
    base, other = estado0(base), estado0(other)
    mesmo, feito = quem_votou(base.get("autor")) == quem_votou(other.get("autor")), set()
    for k, x in other["q"].items():
        if k not in base["q"] or (x and not mesmo):
            base["q"][k] = x
    for k in list(other["v"]) + list(other["c"]):
        if k in feito or k.startswith("resp_"):
            continue
        feito.add(k)
        meus, deles = votos_de(base, k), votos_de(other, k)
        if not meus and not deles:
            continue
        lista, por = [], {}
        for x in meus + deles:
            q = quem_votou(x.get("a"))
            if q not in por:
                por[q] = len(lista)
                lista.append(x)
            elif (x.get("t") or 0) > (lista[por[q]].get("t") or 0):
                x["n"] = x.get("n") or lista[por[q]].get("n")
                lista[por[q]] = x
        p, nota = lista[0], base["n"].get(k)
        base["v"][k] = {"s": p["s"], "a": p.get("a"), "t": p.get("t")}
        base["n"][k] = p.get("n") if meus else junta_nota(nota, p.get("n"), base.get("autor"), p.get("a"))
        if not base["n"][k]:
            del base["n"][k]
        base["c"].pop(k, None)
        if len(lista) > 1:
            base["c"][k] = lista[1:]
    ids = {x.get("id") for x in base["s"]}
    base["s"] += [x for x in other["s"] if x.get("id") not in ids]
    quem = {x.get("quem") for x in base["ses"]}
    base["ses"] += [x for x in other["ses"] if x.get("quem") and x["quem"] not in quem]

    def outra(k, a, texto):
        l = base["c"].setdefault(k, [])
        if all(norm(z.get("x")) != norm(texto) for z in l):
            l.append({"a": a, "x": texto})
    for k, y in other["n"].items():
        x, y = str(base["n"].get(k) or "").strip(), str(y or "").strip()
        if k in feito or not y:
            continue
        if not x:
            base["n"][k] = y
        elif mesmo or norm(x) == norm(y):
            continue
        elif k.startswith("resp_"):
            outra(k, other.get("autor") or "", y)
        else:
            base["n"][k] = junta_nota(x, y, base.get("autor"), other.get("autor"))
    for k, l in other["c"].items():
        if k.startswith("resp_"):
            for z in arr(l):
                if norm(z.get("x")) != norm(base["n"].get(k) or ""):
                    outra(k, z.get("a") or "", z.get("x"))
    return base


def catalogo(d):
    """Chave da validação → rótulo com o id que o agente usa."""
    C = {"ctx_contexto": "Contexto e objetivos", "ctx_e2e": "Visão E2E (macroetapas)"}
    for f in arr(d.get("fluxos")):
        for s in arr(f.get("etapas")):
            C["step_" + s["id"]] = f"Atividade [{s['id']}] {s.get('titulo')}"
            for t in arr(s.get("tarefas")):
                C[f"tk_{s['id']}_{t['id']}"] = f"Tarefa [{s['id']}#{t['id']}] {t.get('acao')}"
    for pre, col, nome in (("persona_", "personas", "Persona"), ("sis_", "sistemas", "Ferramenta"), ("regra_", "regras", "Regra")):
        for x in arr(d.get(col)):
            C[pre + x["id"]] = f"{nome} [{x['id']}] {x.get('nome') or x.get('titulo')}"
    for g in arr(d.get("perguntas")):
        C[g["id"]] = f"Grupo de perguntas “{g.get('titulo')}”"
        for it in arr(g.get("itens")):
            C[f"resp_{g['id']}_{it['id']}"] = f"Pergunta [{g['id']}#{it['id']}] {it.get('texto')}"
    return C


def chave_do_item(d, item):
    """Id que o agente usa (S1, S1#2, erp, RN01, q_sol#1) → chave da validação."""
    C, item = catalogo(d), str(item)
    a, _, b = item.partition("#")
    opcoes = [f"tk_{a}_{b}", f"resp_{a}_{b}"] if b else ["step_" + a, "persona_" + a, "sis_" + a, "regra_" + a, a]
    return next((k for k in opcoes if k in C), None)


def filtrar_estado(d, o):
    """Tira o que se refere a itens que não existem mais. Devolve (estado, quantos votos ficaram de fora)."""
    C, o, fora = catalogo(d), estado0(o), 0
    for g in ("v", "n", "c"):
        for k in list(o[g]):
            if k not in C:
                del o[g][k]
                fora += g == "v"
    o["q"] = {k: x for k, x in o["q"].items() if k in C or "resp_" + k in C}
    return o, fora


def conflitos(o):
    return [k for k in o["c"] if (arr(o["c"][k]) if k.startswith("resp_") else em_conflito(o, k))]


def conflito_txt(o, k):
    if not k.startswith("resp_"):
        return votos_txt(votos_de(o, k))
    return f"{o.get('autor') or '1ª resposta'}: {o['n'].get(k) or ''}; " + "; ".join(f"{z.get('a') or 'sem nome'}: {z['x']}" for z in o["c"][k])


def autores_de(o):
    aut, sala = {}, {}
    for k in o["v"]:
        for x in votos_de(o, k):
            m = RE_SESSAO.search(x.get("a") or "")
            if m:
                sala[m[1]] = 1
            a = RE_SESSAO.sub("", x.get("a") or "")
            if a:
                aut[a] = 1
    for x in o["ses"]:
        if x.get("quem"):
            sala[x["quem"]] = 1
    if o.get("autor"):
        aut[o["autor"]] = 1
    return list(aut), list(sala)


def montar_validacao(d, o):
    """(bloco, itens para revisar, número de mudanças). ✓ confirma, ✕ retira, ✎ e ? ficam "a verificar"; votos
    diferentes ficam "a verificar" e vão para revisão, com os votos."""
    ver, hoje = d["meta"].get("versao") or 1, hoje_iso()
    hj, C, (aut, sala) = data_br(hoje), catalogo(d), autores_de(o)
    up = {k: [] for k in ("etapas", "personas", "sistemas", "regras", "perguntas", "sessoes")}
    rme, rev, cards, eu, listas, conf, n = [], [], {}, {}, [], {}, 0
    etapas = {s["id"]: (f, s) for f in arr(d.get("fluxos")) for s in arr(f.get("etapas"))}

    def voto(k):
        v = o["v"].get(k)
        if isinstance(v, dict) and v.get("s") in VAL:
            return v
        return {"s": "ok"} if k.startswith("tk_") and o["q"].get(k) else None

    def quem(k):
        return ", ".join(dict.fromkeys(x["a"] for x in votos_de(o, k) if x.get("a")))

    def notas(k):
        l = [x for x in votos_de(o, k) if x.get("n")]
        return "; ".join((f"{x['a']}: " if len(l) > 1 and x.get("a") else "") + x["n"] for x in l) or str(o["n"].get(k) or "").strip()

    def ext(k):
        return (f" ({quem(k)})" if quem(k) else "") + (f": {notas(k)}" if notas(k) else "")

    def card(t, tag, x):
        cards.setdefault(t, []).append({"tag": tag, "texto": x})

    def mudar(sid):
        return eu.setdefault(sid, {"id": sid})

    for sid, (f, s) in etapas.items():
        ed, fora = [], []
        for t in arr(s.get("tarefas")):
            k = f"tk_{sid}_{t['id']}"
            v = voto(k)
            if not v:
                continue
            rot = t.get("acao")
            if em_conflito(o, k):
                if not t.get("verificar"):
                    ed.append({"id": t["id"], "verificar": True})
                n += 1
                rev.append(f"CONFLITO · Tarefa [{sid}#{t['id']}] {rot} — {votos_txt(votos_de(o, k))}")
                card(f["nome"], "verificar", "Votos diferentes · tarefa: " + rot)
            elif v["s"] == "ok":
                if t.get("verificar"):
                    ed.append({"id": t["id"], "verificar": None})
                    n += 1
                    card(f["nome"], "confirmado", "Tarefa confirmada: " + rot)
            elif v["s"] == "nao":
                ed.append({"id": t["id"], "remover": True})
                fora.append(rot)
                n += 1
                card(f["nome"], "removido", "Tarefa retirada: " + rot)
            else:
                if not t.get("verificar"):
                    ed.append({"id": t["id"], "verificar": True})
                rev.append(f"Tarefa [{sid}#{t['id']}] {rot} — {VAL[v['s']][1]}{ext(k)}")
                card(f["nome"], "verificar", "Tarefa: " + rot)
        if ed:
            listas.append({"id": sid, "tarefas": ed})
        if fora:
            mudar(sid)["mudanca"] = ((s["mudanca"] + " " if s.get("mudanca") else "")
                                     + f"Tarefa(s) retirada(s) na validação de {hj}: {'; '.join(fora)}.").strip()
    for sid, (f, s) in etapas.items():
        k = "step_" + sid
        v, st = voto(k), s.get("status") or "doc"
        if not v:
            continue
        if em_conflito(o, k):
            if st in ("ok", "doc"):
                mudar(sid)["status"] = "val"
            n += 1
            rev.append(f"CONFLITO · Atividade [{sid}] {s['titulo']} — {votos_txt(votos_de(o, k))}")
            card(f["nome"], "verificar", "Votos diferentes: " + s["titulo"])
        elif v["s"] == "ok":
            if st in ("doc", "val"):
                mudar(sid)["status"] = "ok"
                n += 1
                conf.setdefault(f["nome"], []).append(s["titulo"])
            if notas(k):
                rev.append(f"Atividade [{sid}] {s['titulo']} — confirmada com comentário{ext(k)}")
        elif v["s"] == "nao" and st not in ("gap", "fut"):
            rme.append({"id": sid, "motivo": f"Não acontece — validação de {hj}" + (f" ({quem(k)})" if quem(k) else "")
                        + (f": {notas(k)}" if notas(k) else ".")})
            n += 1
            card(f["nome"], "removido", s["titulo"])
            listas = [x for x in listas if x["id"] != sid]
            eu.pop(sid, None)
        else:
            if st in ("ok", "doc"):
                mudar(sid)["status"] = "val"
                n += 1
            rev.append(f"Atividade [{sid}] {s['titulo']} — {VAL[v['s']][1]}{ext(k)}")
            card(f["nome"], "verificar", s["titulo"])
    up["etapas"] = list(eu.values())
    for f, tits in conf.items():
        card(f, "confirmado", f"{len(tits)} atividade(s) validada(s): {'; '.join(tits)}")
    for pre, col, um, varios in (("persona_", "personas", "Persona", "Personas"), ("sis_", "sistemas", "Ferramenta", "Ferramentas e dados"),
                                 ("regra_", "regras", "Regra", "Regras de negócio")):
        for x in arr(d.get(col)):
            k, nm = pre + x["id"], x.get("nome") or x.get("titulo")
            v = voto(k)
            if not v:
                continue
            aberto = not x.get("status") or x["status"] in ("ok", "doc")
            if em_conflito(o, k):
                if aberto:
                    up[col].append({"id": x["id"], "status": "val"})
                n += 1
                rev.append(f"CONFLITO · {um} [{x['id']}] {nm} — {votos_txt(votos_de(o, k))}")
                card(varios, "verificar", "Votos diferentes: " + nm)
            elif v["s"] == "ok":
                if x.get("status") != "ok":
                    up[col].append({"id": x["id"], "status": "ok"})
                    n += 1
                    card(varios, "confirmado", nm)
                if notas(k):
                    rev.append(f"{um} [{x['id']}] {nm} — confirmada com comentário{ext(k)}")
            else:
                if aberto:
                    up[col].append({"id": x["id"], "status": "val"})
                    n += 1
                rev.append(f"{um} [{x['id']}] {nm} — {VAL[v['s']][1]}{ext(k)}")
                card(varios, "verificar", nm)
    for g in arr(d.get("perguntas")):
        its = []
        for it in arr(g.get("itens")):
            if it.get("resposta"):
                continue
            ident, rot, t = f"{g['id']}_{it['id']}", f"[{g['id']}#{it['id']}]", it.get("texto")
            r = str(o["n"].get("resp_" + ident) or "").strip()
            if arr(o["c"].get("resp_" + ident)):
                rev.append(f"CONFLITO · Pergunta {rot} {t} — {conflito_txt(o, 'resp_' + ident)}")
            elif o["q"].get(ident) and r:
                its.append({"id": it["id"], "texto": t, "resposta": r})
                n += 1
                card("Perguntas respondidas", "respondida", t)
            elif o["q"].get(ident):
                rev.append(f"Pergunta {rot} marcada como respondida, sem texto: {t} — registrar a resposta")
            elif r:
                rev.append(f"Pergunta {rot} sem resposta conclusiva: {t} — {r}")
        if its:
            up["perguntas"].append({"id": g["id"], "itens": its})
    nomes = {f["id"]: f.get("nome") for f in arr(d.get("fluxos"))}
    for x in o["s"]:
        if x.get("texto"):
            rev.append(f"Sugestão ({x.get('tipo') or 'item'}" + (f" em {nomes[x['fluxo']]}" if x.get("fluxo") in nomes else "")
                       + f"): {x['texto']}" + (f" — {x['a']}" if x.get("a") else ""))
    for k, t in o["n"].items():
        t = str(t or "").strip()
        if t and k not in o["v"] and not k.startswith("resp_") and not (k.startswith("tk_") and o["q"].get(k)):
            rev.append(f"Comentário em {C.get(k, k)}: {t}")
    if not n and not rev:
        return None, [], 0
    up["sessoes"].append({"data": hoje, "titulo": "Validação no mapa interativo" + (" (modo sessão)" if sala else "") + f" · v{ver}",
                          "tipo": "validação", "participantes": sala or aut, "registrado_por": aut if sala else None,
                          "resumo": f"{n} mudança(s) aplicada(s); {len(rev)} item(ns) para revisar."})
    b = {"mapa_asis": "atualizacao", "projeto": d["meta"]["projeto"],
         "resumo": f"Validações da v{ver}" + (f" ({', '.join(aut)})" if aut else "") + f" → v{ver + 1}",
         "set": {"meta": {"versao": ver + 1, "data": hoje},
                 "validacao": {"kick": "Validação AS IS · " + hj, "titulo": "O que mudou nesta versão",
                               "descricao": f"Validações registradas no mapa v{ver}" + (f" por {', '.join(aut)}" if aut else "")
                               + (f", em modo sessão com {', '.join(sala)}" if sala else "") + "."
                               + (f" {len(rev)} ponto(s) seguem para revisão." if rev else ""),
                               "cards": [{"titulo": t, "itens": i} for t, i in cards.items()], "revisar": rev}},
         "upsert": {k: v for k, v in up.items() if v}, "listas": {"etapas": listas} if listas else {},
         "remover": {"etapas": rme} if rme else {}}
    return b, rev, n


def decidir(d, o, decisoes):
    """Aplica o que o time decidiu sobre os conflitos (ou qualquer item): [{"item": "S1", "decisao": "ok", "nota": ""}] ou
    [{"item": "q_sol#1", "resposta": "..."}]. Devolve os erros."""
    erros = []
    for x in arr(decisoes):
        k = chave_do_item(d, x.get("item")) if isinstance(x, dict) else None
        if not k:
            erros.append(f"decisoes: item '{x.get('item') if isinstance(x, dict) else x}' não existe no mapa.")
        elif k.startswith("resp_"):
            if not x.get("resposta"):
                erros.append(f"decisoes: falta \"resposta\" em {x['item']}.")
                continue
            o["n"][k], o["q"][k[5:]] = str(x["resposta"]), True
            o["c"].pop(k, None)
        elif x.get("decisao") not in VAL:
            erros.append(f"decisoes: em {x['item']}, \"decisao\" é ok, ajustar, nao ou naosei.")
        else:
            antes = votos_txt(votos_de(o, k))
            o["c"].pop(k, None)
            o["v"][k] = {"s": x["decisao"], "a": x.get("quem") or "Decisão do time", "t": 0}
            nota = ". ".join(t for t in (x.get("nota"), f"Votos: {antes}" if antes and x["decisao"] != "ok" else "") if t)
            o["n"].pop(k, None)
            if nota:
                o["n"][k] = nota
    return erros

# ==== produto/mapeador-as-is/codigo/mapa_html.py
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

# ==== produto/mapeador-as-is/codigo/cli_mapa.py
# ---------------------------------------------------------------- linha de comando
# A ferramenta de execução é um terminal (bash): o agente roda um comando só, com o pedido em JSON entre
# aspas simples como argumento. Ações: novo, ler, ver, atualizar, validacoes, incorporar, aceite, desfazer, json, exemplo.
import sys

LIMITE_SAIDA = 7000


def pasta_de_trabalho():
    """Onde gravar: /mnt/data no Copilot e /mnt/user-data/outputs no Claude."""
    if os.environ.get("MAPA_PASTA"):
        return os.environ["MAPA_PASTA"]
    return next((x for x in ("/mnt/user-data/outputs", "/mnt/data") if os.path.isdir(x) and os.access(x, os.W_OK)), os.getcwd())


def ler_pedido(argv, pasta):
    args = argv[1:]
    if not args:
        return None, "sem pedido: rode o script com o pedido em JSON entre aspas simples no fim do comando"
    if not args[0].lstrip().startswith("{") and args[0].endswith(".json") and os.path.isfile(args[0]):
        with open(args[0], encoding="utf-8-sig") as f:
            texto = f.read()
    elif len(args) > 1:
        return None, f"o pedido chegou partido em {len(args)} pedaços: ponha o JSON inteiro entre aspas simples, num argumento só"
    else:
        texto = args[0]
    try:
        p = json.loads(texto, strict=False)
    except json.JSONDecodeError as e:
        perto = texto[max(0, e.pos - 40):e.pos + 25].replace("\n", " ")
        return None, (f"JSON quebrado ({e.msg}, perto de «{perto}»): chaves e textos entre aspas duplas; aspas duplas dentro de um "
                      "texto viram \\\"; apóstrofo no texto: use ’ ou \\u0027")
    return (p, None) if isinstance(p, dict) else (None, "o pedido é um objeto JSON, entre chaves { }")


def paginar(linhas, parte):
    """Imprime uma parte de até LIMITE_SAIDA caracteres, para a saída chegar inteira ao agente."""
    partes, atual, n = [], [], 0
    for l in linhas:
        while len(l) > LIMITE_SAIDA:
            l, resto = l[:LIMITE_SAIDA], l[LIMITE_SAIDA:]
            partes += [atual, [l]] if atual else [[l]]
            atual, n, l = [], 0, resto
        if n + len(l) > LIMITE_SAIDA and atual:
            partes.append(atual)
            atual, n = [], 0
        atual.append(l)
        n += len(l) + 1
    partes.append(atual)
    parte = min(max(numero(parte) or 1, 1), len(partes))
    print("\n".join(partes[parte - 1]))
    if len(partes) > 1:
        print(f"\n[parte {parte} de {len(partes)}" + (f" · para seguir, o mesmo pedido com \"parte\": {parte + 1}]" if parte < len(partes) else " · última]"))


def cabecalho(a, P):
    m = a["mapa"]["meta"]
    L = [f"MAPA: {m['projeto']} v{m['versao']} · {os.path.basename(a['arquivo'])} · atualizado em {data_br(m.get('data'))}",
         f"Etapa: {dict(ETAPAS)[P['etapa']]} · Próximo marco: {P['marco']['titulo']}"
         + (f" ({data_br(P['marco']['data'])})" if P["marco"].get("data") else "")
         + (f" · decide: {P['marco']['quem_decide']}" if P["marco"].get("quem_decide") else ""),
         f"Andamento: {P['completos']} de {P['total']} itens completos · {P['perguntas']} pergunta(s) aberta(s), {P['bloqueia']} bloqueiam o marco",
         linha_prontidao(P)]
    return L


def linha_prontidao(P):
    p = P["prontidao"]
    fim = f"aceito por {p['aceite']['quem']}" if p["aceite"] else "PRONTO PARA O ACEITE do negócio" if p["pronto"] else "ainda não está pronto para o aceite"
    return f"Prontidão: {p['atendidos']} de {p['total']} critérios · {fim}"


def linhas_prontidao(P, limite):
    L = []
    for c in P["prontidao"]["criterios"]:
        L.append(f"- {'✓' if c['ok'] else '○'} {c['titulo']}" + (f" ({c['nota']})" if c["nota"] else ""))
        L += [f"   - falta: {x}" for x in c["faltam"][:limite]]
        if len(c["faltam"]) > limite:
            L.append(f"   - e mais {len(c['faltam']) - limite}")
    a = P["prontidao"]["aceite"]
    if a and a.get("ressalvas"):
        L.append(f"Ressalvas do aceite: {a['ressalvas']}" + (f" · em aberto na data: {'; '.join(a['em_aberto'])}" if a.get("em_aberto") else ""))
    return L


def linhas_pauta(P, detalhe):
    L = []
    for i, b in enumerate(P["pauta"], 1):
        quem = f" ({', '.join(filter(None, b['pessoas']))})" if b["pessoas"] and b["pessoas"] != [b["nome"]] else ""
        hist = "sem pessoa cadastrada" if b["entrevistado"] is None else (f"última conversa {data_br(b['ultima'])}" if b["entrevistado"] else "ainda não entrevistado")
        L.append(f"{i}. {b['nome']}{quem} [{b['id']}] — ~{b['minutos']} min · {hist} · " + "; ".join(b["objetivos"])
                 + (f" · {b['bloqueia']} pergunta(s) bloqueante(s)" if b["bloqueia"] else "") + (" · dividir em duas conversas" if b["minutos"] > 90 else ""))
        if detalhe:
            L += [f"   - {x['titulo']} [{x['ref']}]: falta {', '.join(x['falta'])}" for x in b["abertos"]]
            L += [f"   - {'BLOQUEIA · ' if q['bloqueia'] else ''}Pergunta [{q['id']}] {q['texto']}" for q in b["perguntas"]]
    return L


def acao_ler(pasta, p):
    a = escolher_base(pasta, p)
    d, P = a["mapa"], calcular_pendencias(a["mapa"])
    c, L = d.get("contexto") or {}, cabecalho(a, P)

    def falta(tipo, ref):
        f = P["falta"].get((tipo, ref))
        return f" — falta: {', '.join(f)}" if f else ""
    pend = pendentes(pasta, a)
    if pend:
        L.append(f'VALIDAÇÕES AINDA NÃO INCORPORADAS: {pend} (rode "validacoes")')
    rev = arr((d.get("validacao") or {}).get("revisar"))
    if rev:
        L += ["", f"## Para revisar com o time ({len(rev)})"] + [f"- {x}" for x in rev]
    av = avisos_visao(d)
    if av:
        L += ["", "## Visão geral a reescrever (proponha ao usuário)"] + [f"- {x[13:]}" for x in av]
    L += ["", "## Contexto" + falta("contexto", "contexto")]
    L += [f"- {r}: {curto(re.sub(chr(10), ' ', str(c[k])), 240)}" for k, r in (("descricao", "Como funciona hoje"), ("problema", "Problema")) if c.get(k)]
    L += [f"- Objetivo: {curto(x, 140)}" for x in arr(c.get("objetivos"))]
    L += ["", "## Prontidão para o aceite"] + linhas_prontidao(P, 3)
    L += ["", "## Próximas conversas"] + (linhas_pauta(P, False) or ["- nada pendente"])
    L += ["", "## Perguntas abertas [grupo#id] · quem responde"]
    for g in arr(d.get("perguntas")):
        L += [f"- [{g['id']}#{it['id']}] {it.get('quem') or g.get('quem') or 'PM'}{' · BLOQUEIA' if it.get('bloqueia') else ''} · {it.get('texto')}"
              for it in arr(g.get("itens")) if not it.get("resposta")]
    L += ["", "## Macroetapas" + falta("macro", "e2e")] + [f"- {x['id']} · {x.get('titulo')}" + (f" → {x['fluxo']}" if x.get("fluxo") else "") for x in arr(d.get("macro"))]
    L += ["", "## Fluxos e atividades: id [raia] título · tarefas · dores · status"]
    for f in arr(d.get("fluxos")):
        L.append(f"### {f['id']} · {f.get('nome')} (raias: {', '.join(map(str, arr(f.get('raias'))))})")
        L += [f"- {s['id']} [{raia_de(f, s)}] {s.get('titulo')} · {len(arr(s.get('tarefas')))}t {len(arr(s.get('dores')))}d · {s.get('status') or 'doc'}{ {'sim': ' · CRÍTICA', 'sugerida': ' · crítica?'}.get(critica_de(s), '')}{falta('atividade', s['id'])}"
              for s in arr(f.get("etapas"))]
        if arr(f.get("removidos")):
            L.append("- Retiradas (não reutilizar o id): " + ", ".join(str(r.get("id")) for r in f["removidos"]))
    for col, tit, tipo in (("personas", "Personas", "persona"), ("sistemas", "Ferramentas e dados", "sistema"), ("regras", "Regras", "regra")):
        L += ["", f"## {tit}"] + [f"- {x['id']} · {x.get('nome') or x.get('titulo')}{falta(tipo, x['id'])}" for x in arr(d.get(col))]
    L += ["", "## Pessoas"] + [f"- {x['id']} · " + " · ".join(str(x[k]) for k in ("nome", "cargo", "persona", "papel") if x.get(k)) for x in arr(d.get("pessoas"))]
    L += ["", "## Outros"]
    for col, tit in (("indicadores", "Indicadores"), ("oportunidades", "Oportunidades"), ("fontes", "Fontes")):
        if arr(d.get(col)):
            L.append(f"- {tit}: " + "; ".join(f"{x.get('id') or '—'} · {curto(x.get('nome') or x.get('titulo') or x.get('descricao'), 60)}" for x in d[col]))
    if arr(d.get("glossario")):
        L.append("- Glossário: " + ", ".join(str(x[0] if isinstance(x, list) else x.get("termo")) for x in d["glossario"]))
    if arr(d.get("sessoes")):
        L.append("- Sessões: " + "; ".join(f"{data_br(s.get('data'))} {s.get('titulo')}{' (planejada)' if s.get('planejada') else ''}" for s in d["sessoes"]))
    paginar(L, p.get("parte"))
    return 0


def acao_ver(pasta, p):
    """O conteúdo inteiro dos itens pedidos, com os ids de tarefas e perguntas. "pauta": o que falta, por pessoa. "prontidao": o critério de saída."""
    a = escolher_base(pasta, p)
    d, L = a["mapa"], []
    for item in arr(p.get("itens")) or ["pauta"]:
        if item == "pauta":
            P = calcular_pendencias(d)
            L += cabecalho(a, P) + ["", "## O que falta, e com quem"] + linhas_pauta(P, True) + [""]
            continue
        if item == "prontidao":
            P = calcular_pendencias(d)
            L += cabecalho(a, P) + ["", "## Prontidão para o aceite"] + linhas_prontidao(P, 50) + [""]
            continue
        achou = [(item, d[item])] if item in d and not str(item).startswith("_") else []
        for col in ("fluxos", "personas", "pessoas", "sistemas", "regras", "macro", "perguntas", "indicadores", "oportunidades", "fontes"):
            achou += [(f"{COL_NOME[col]} {x['id']}", x) for x in arr(d.get(col)) if isinstance(x, dict) and x.get("id") == item]
        ach = achar_etapa(d, item)
        achou += [(f"atividade {item} (fluxo {ach[0]['id']})", ach[0]["etapas"][ach[1]])] if ach else []
        if not achou:
            L.append(f"'{item}' não existe no mapa.")
        for r, x in achou:
            if isinstance(x, list):
                L += [f"## {r}"] + [json.dumps(y, ensure_ascii=False) for y in x]
            elif isinstance(x, dict):
                L.append(f"## {r}")
                for k, v in x.items():
                    if k == "_nid":
                        continue
                    if isinstance(v, list) and any(isinstance(y, dict) for y in v):
                        L += [f"{k}:"] + ["  - " + json.dumps(y, ensure_ascii=False) for y in v]
                    else:
                        L.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
            else:
                L += [f"## {r}", str(x)]
    paginar(L, p.get("parte"))
    return 0


def relatorio(R, limite=40):
    L = [f"MUDANÇAS ({len(R.log)}):"] + [f"  - {a} · {t}{' · ' + x if x else ''}" for a, t, x in R.log[:limite]]
    if len(R.log) > limite:
        L.append(f"  … e mais {len(R.log) - limite}")
    if R.avisos:
        L += [f"AVISOS ({len(R.avisos)}):"] + [f"  - {x}" for x in R.avisos[:15]]
    return L


def entregar(destino, d):
    P = calcular_pendencias(d)
    L = [f"Andamento: {P['completos']} de {P['total']} itens completos · {P['perguntas']} pergunta(s) aberta(s), {P['bloqueia']} bloqueiam o marco",
         linha_prontidao(P)]
    if P["pauta"]:
        L += ["Falta ouvir primeiro:"] + ["  " + x for x in linhas_pauta(P, False)[:3]]
    print("\n".join(L))
    print(f"\nENTREGAR 1 ARQUIVO, com um link de download: {destino}")


def erros_saida(R):
    print(f"NÃO GRAVADO: {len(R.erros)} problema(s). Corrija o bloco e rode de novo.")
    print("\n".join(f"  ERRO  {x}" for x in R.erros[:20]))
    if R.avisos:
        print("\n".join(f"  aviso {x}" for x in R.avisos[:10]))
    return 1


def acao_atualizar(pasta, p, novo=False):
    blocos = [b for b in arr(p.get("bloco")) if isinstance(b, dict)]
    if not blocos:
        raise Falha('falta "bloco" com set, upsert, listas ou remover')
    if novo:
        proj = p.get("projeto") or blocos[0].get("projeto") or ((blocos[0].get("set") or {}).get("meta") or {}).get("projeto")
        if not proj:
            raise Falha('para começar um mapa, diga o nome em "projeto"')
        ja = [a for a in listar(pasta) if a["mapa"] and slug(projeto_de(a)) == slug(proj)]
        if ja:
            raise Falha(f'já existe um mapa de {proj} nesta conversa ({os.path.basename(max(ja, key=recencia)["arquivo"])}): use {{"acao": "atualizar"}}')
        d, estado, antes = novo_mapa(str(proj)), {}, None
    else:
        a = escolher_base(pasta, p)
        d, estado, antes = a["mapa"], a["bruto"], a["mapa"]["meta"].get("versao")
        proj = d["meta"]["projeto"]
    T = Resultado()
    for i, b in enumerate(blocos, 1):
        if b.get("projeto") and slug(b["projeto"]) != slug(proj):
            raise Falha(f'o bloco é do projeto "{b["projeto"]}", e o mapa é "{proj}"')
        d, R = simular(d, b)
        pre = f"Bloco {i}: " if len(blocos) > 1 else ""
        T.log += R.log
        T.avisos += [pre + x for x in R.avisos]
        T.erros += [pre + x for x in R.erros]
        T.sem_mudanca += R.sem_mudanca
    if T.erros:
        return erros_saida(T)
    if not T.log:
        print("NADA MUDOU: o bloco só repete o que já está no mapa. Nenhum arquivo novo.")
        return 0
    if p.get("so_conferir"):
        print("CONFERIDO, sem gravar.\n" + "\n".join(relatorio(T)))
        return 0
    destino = gravar(pasta, d, estado, antes)
    print(f"GRAVADO: {destino}")
    print("\n".join(relatorio(T)))
    entregar(destino, d)
    return 0


def acao_aceite(pasta, p):
    """Registra quem do negócio aceitou o mapa, na versão atual. "retirar": true desfaz o registro."""
    x = {k: p[k] for k in ("quem", "papel", "data", "ressalvas", "retirar") if p.get(k)}
    b = {"mapa_asis": "atualizacao", "resumo": "Aceite do negócio", "aceite": x}
    return acao_atualizar(pasta, dict(p, bloco=dict(b, projeto=p["projeto"]) if p.get("projeto") else b))


def reunir(pasta, p):
    """(base, estado reunido, avisos, arquivos usados): junta as validações das cópias devolvidas pelo time."""
    base = escolher_base(pasta, p)
    d, avisos, usados = base["mapa"], [], []
    ver, estado = numero(d["meta"].get("versao")), None
    fontes = [achar_nome(pasta, n) for n in arr(p.get("arquivos"))] if p.get("arquivos") else listar(pasta)
    if not any(os.path.samefile(a["arquivo"], base["arquivo"]) for a in fontes):
        fontes.insert(0, base)
    for a in sorted(fontes, key=lambda a: (not os.path.samefile(a["arquivo"], base["arquivo"]), a["arquivo"])):
        nome = os.path.basename(a["arquivo"])
        if slug(projeto_de(a)) != slug(d["meta"]["projeto"]):
            if tem_dados(a["estado"]):
                avisos.append(f"{nome}: é do projeto {projeto_de(a)}; ficou de fora.")
            continue
        if not tem_dados(a["estado"]):
            continue
        v = numero(a["mapa"]["meta"].get("versao") if a["mapa"] else a["estado"].get("versao"))
        if v != ver and not p.get("outras_versoes"):
            avisos.append(f"{nome}: as notas são da v{v or '?'}, e o mapa está na v{ver}; ficou de fora, porque podem já ter sido incorporadas. "
                          "Se não foram, repita com \"outras_versoes\": true.")
            continue
        o, fora = filtrar_estado(d, a["estado"])
        if fora:
            avisos.append(f"{nome}: {fora} validação(ões) são de itens que não existem mais; ficaram de fora.")
        if tem_dados(o):
            estado = o if estado is None else juntar_estados(estado, o)
            usados.append(f"{nome}" + (f" ({o['autor']})" if o.get("autor") else ""))
    return base, estado, avisos, usados


def pendentes(pasta, a):
    _, o, _, _ = reunir(pasta, {"arquivo": os.path.basename(a["arquivo"])})
    if not o:
        return ""
    return f"{len(o['v'])} validação(ões), {sum(bool(x) for x in o['n'].values())} comentário(s) ou resposta(s), {len(o['s'])} sugestão(ões), {len(conflitos(o))} conflito(s)"


def acao_validar(pasta, p, gravar_mesmo):
    base, o, avisos, usados = reunir(pasta, p)
    d = base["mapa"]
    if o is None:
        print(f"Nenhuma validação para incorporar em {d['meta']['projeto']} v{d['meta']['versao']}.")
        print("\n".join(f"  aviso {x}" for x in avisos))
        return 0
    erros = decidir(d, o, p.get("decisoes"))
    if erros:
        raise Falha(" ".join(erros))
    C, conf = catalogo(d), conflitos(o)
    bloco, rev, n = montar_validacao(d, o)
    L = [f"VALIDAÇÕES de {d['meta']['projeto']} v{d['meta']['versao']} · {len(usados)} arquivo(s): {'; '.join(usados)}"]
    L += [f"  aviso {x}" for x in avisos]
    if conf:
        L += ["", f"CONFLITOS ({len(conf)}): o time decide, não o agente"] + [f"  - {C.get(k, k)} — {conflito_txt(o, k)}" for k in conf]
    if not bloco:
        L.append("Nada a mudar no mapa.")
        paginar(L, p.get("parte"))
        return 0
    novo, R = simular(d, bloco)
    if R.erros:
        return erros_saida(R)
    if gravar_mesmo:
        destino = gravar(pasta, novo, {}, d["meta"]["versao"], limpo=True)
        L.insert(0, f"GRAVADO: {destino}")
    else:
        L.append("\nPRÉVIA: nada foi gravado.")
    L += [""] + relatorio(R)
    resto = [x for x in rev if not x.startswith("CONFLITO")]
    if resto:
        L += ["", f"PARA REVISAR COM O USUÁRIO ({len(resto)}):"] + [f"  - {x}" for x in resto]
    if conf and gravar_mesmo:
        L.append("Os conflitos ficaram \"a verificar\" no mapa, na lista \"Para revisar com o time\".")
    paginar(L, p.get("parte"))
    if gravar_mesmo:
        entregar(destino, novo)
    return 0


def acao_desfazer(pasta, p):
    atual = escolher_base(pasta, p)
    outros = [a for a in listar(pasta) if a["mapa"] and slug(projeto_de(a)) == slug(projeto_de(atual))
              and (a["mapa"].get("_rev") or 0) < (atual["mapa"].get("_rev") or 0)]
    if not outros:
        raise Falha("não há versão anterior deste mapa nesta conversa: peça para anexar o arquivo anterior")
    ant = max(outros, key=lambda a: a["mapa"].get("_rev") or 0)
    d, de = ant["mapa"], os.path.basename(ant["arquivo"])
    d["_rev"] = atual["mapa"].get("_rev") or 0
    if d["meta"].get("versao") == atual["mapa"]["meta"].get("versao"):
        d["meta"]["revisao"] = atual["mapa"]["meta"].get("revisao")
    # a versão desfeita sai da conversa como mapa corrente: sem isso, uma v+1 continuaria sendo a mais recente
    if numero(atual["mapa"]["meta"].get("versao")) > numero(d["meta"].get("versao")):
        try:
            os.replace(atual["arquivo"], atual["arquivo"] + ".desfeito")
        except OSError:
            raise Falha(f'"{os.path.basename(atual["arquivo"])}" foi anexado pelo usuário: para voltar à versão anterior, peça só o arquivo dela, numa conversa nova')
    destino = gravar(pasta, d, ant["bruto"], d["meta"]["versao"])
    print(f"GRAVADO: {destino}\nVoltou ao conteúdo de {de}.")
    entregar(destino, d)
    return 0


def acao_json(pasta, p):
    d = copy.deepcopy(escolher_base(pasta, p)["mapa"])
    d.pop("_rev", None)
    destino = os.path.join(pasta, nome_arquivo(d, ".json"))
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print(f"GRAVADO: {destino}\nENTREGAR 1 ARQUIVO, com um link de download: {destino}")
    return 0


def acao_exemplo(pasta, p):
    d, modelo = _json(achar_asset(EXEMPLO)), achar_asset(MODELO)
    if not d or not modelo:
        raise Falha("o exemplo não foi encontrado na skill; suba de novo o .zip da mapa-codigo com a pasta assets/")
    destino = os.path.join(pasta, "Exemplo de mapa AS IS.html")
    normalizar_ids(d)
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(embutir(modelo, d, {}))
    print(f"GRAVADO: {destino} (mapa fictício)\nENTREGAR 1 ARQUIVO, com um link de download: {destino}")
    return 0


ACOES = {"novo": lambda q, p: acao_atualizar(q, p, True), "ler": acao_ler, "ver": acao_ver, "atualizar": acao_atualizar,
         "validacoes": lambda q, p: acao_validar(q, p, False), "incorporar": lambda q, p: acao_validar(q, p, True),
         "aceite": acao_aceite, "desfazer": acao_desfazer, "json": acao_json, "exemplo": acao_exemplo}


def main(argv=None):
    pasta = pasta_de_trabalho()
    p, erro = ler_pedido(argv or sys.argv, pasta)
    if erro:
        print(f"PEDIDO INVÁLIDO: {erro}. Nada foi feito; corrija e rode de novo, uma vez.")
        return 2
    if p.get("acao") not in ACOES:
        print(f"PEDIDO INVÁLIDO: \"acao\" é uma destas: {', '.join(ACOES)}.")
        return 2
    try:
        return ACOES[p["acao"]](pasta, p)
    except Falha as e:
        print(f"ERRO (nada foi gravado): {e}.")
        return 1
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        print(f"ERRO (nada foi gravado): o bloco ou o arquivo tem um formato que o script não reconhece ({type(e).__name__}: {e}).")
        return 1


if __name__ == "__main__":
    sys.exit(main())
