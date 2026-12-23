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
