# ---------------------------------------------------------------- o que falta, e com quem (igual ao calcPend do HTML)
import math

ETAPAS = [("preparacao", "Preparação"), ("entrevistas", "Entrevistas"), ("validacao", "Validação com o negócio"),
          ("validado", "AS IS validado"), ("handoff", "Handoff TO BE / PRD")]
MARCO_PADRAO = {"preparacao": "Kickoff e primeiras entrevistas", "entrevistas": "Sessão de validação do AS IS",
                "validacao": "AS IS validado com o negócio", "validado": "Handoff para TO BE / PRD",
                "handoff": "Discovery concluído"}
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
