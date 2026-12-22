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


def etapa_atual(d):
    meta = d.get("meta") or {}
    if meta.get("etapa") in dict(ETAPAS):
        return meta["etapa"]
    fl = arr(d.get("fluxos"))
    if not fl:
        return "preparacao"
    asis = [s for f in fl for s in arr(f.get("etapas")) if (s.get("status") or "doc") not in ("gap", "fut")]
    bloq = any(isinstance(it, dict) and it.get("bloqueia") and not it.get("resposta")
               for g in arr(d.get("perguntas")) for it in arr(g.get("itens")))
    if asis and all(s.get("status") == "ok" for s in asis) and not bloq:
        return "validado"
    if any(not s.get("planejada") and "valid" in norm(s.get("tipo") or "") for s in arr(d.get("sessoes"))):
        return "validacao"
    return "entrevistas"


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
        bloco(ch)["itens"].append({"tipo": tipo, "ref": ref, "titulo": titulo, "grupo": grupo, "falta": falta,
                                   "estado": "ok" if not falta else "vazio" if len(falta) == len(checks) else "parcial"})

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
            checks = [(s.get("descricao"), "descrição")]
            if st not in ("gap", "fut"):
                checks += [(s.get("frequencia"), "frequência"), (arr(s.get("sistemas")), "sistema"),
                           (len(arr(s.get("tarefas"))) >= 2, "tarefas"),
                           (arr(s.get("entradas")) or arr(s.get("saidas")), "entradas/saídas"), (st == "ok", "validação")]
            tile(dono(own), "atividade", s["id"], f"{i + 1}. {s.get('titulo')}", checks, f.get("nome"))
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
        mins = sum(2 if x["falta"] == ["validação"] else MIN_PAUTA[x["tipo"]][0 if x["estado"] == "vazio" else 1] for x in ab)
        mins = max(15, math.ceil((mins + 3 * len(b["perguntas"])) / 15) * 15)
        completar = sum(x["tipo"] == "atividade" and any(t != "validação" for t in x["falta"]) for x in ab)
        validar = sum("validação" in x["falta"] for x in ab)
        obj = [f"detalhar {completar} atividade(s)"] if completar else []
        obj += [f"validar {validar} item(ns)"] if validar else []
        obj += [t for k, t in (("persona", "completar o perfil"), ("contexto", "fechar contexto e objetivos"),
                               ("macro", "fechar a visão E2E")) if any(x["tipo"] == k for x in ab)]
        ns = sum(x["tipo"] == "sistema" for x in ab)
        obj += [f"completar {ns} ferramenta(s)"] if ns else []
        obj += [f"responder {len(b['perguntas'])} pergunta(s)"] if b["perguntas"] else []
        pauta.append(dict(b, abertos=ab, minutos=mins, objetivos=obj, vazios=sum(x["estado"] == "vazio" for x in ab)))
    pauta.sort(key=lambda b: (b["id"] == "_pm", -b["bloqueia"], b["entrevistado"] is not False, -b["vazios"], -b["minutos"]))
    et = etapa_atual(d)
    marco = {k: v for k, v in (meta.get("proximo_marco") or {}).items() if v} if isinstance(meta.get("proximo_marco"), dict) else {}
    marco.setdefault("titulo", MARCO_PADRAO[et])
    tiles = [x for b in blocos.values() for x in b["itens"]]
    perg = [q for b in blocos.values() for q in b["perguntas"]]
    return {"etapa": et, "marco": marco, "blocos": blocos, "pauta": pauta, "completos": sum(x["estado"] == "ok" for x in tiles),
            "total": len(tiles), "perguntas": len(perg), "bloqueia": sum(q["bloqueia"] for q in perg),
            "falta": {(x["tipo"], x["ref"]): x["falta"] for x in tiles if x["falta"]}}
