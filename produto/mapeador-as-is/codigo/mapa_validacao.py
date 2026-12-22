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
