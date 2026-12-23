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
