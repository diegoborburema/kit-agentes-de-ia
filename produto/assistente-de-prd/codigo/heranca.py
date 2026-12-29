# ---------------------------------------------------------------- PRD: herança do painel da solução
# O painel do Arquiteto de Solução (HTML, formato solucao-2) já responde quase tudo o que o Gate 1 pede (etapas 01 a
# 03). Esta parte leva cada resposta ao campo do PRD, sem inventar: o que o painel não tem vira lacuna, o que é
# proposta entra com [validar: sponsor], e o que diverge do PRD não é trocado sem o usuário pedir.
# Montado depois de prd_docx.py e antes de cli_prd.py (usa ler_prd, MARCADO, _n e prd_gravar).
import json
import os
import re

HER_VALIDAR = " [validar: sponsor]"
HER_MOSCOW = {"must": "Must", "should": "Should", "could": "Could"}
HER_NFR = (("Frequência de atualização", ("frequenc", "atualiza", "latenc")),
           ("Disponibilidade", ("disponib", "horario")),
           ("Perfis de acesso", ("acesso", "perfi", "alcada")),
           ("Desempenho", ("desempenh", "tempo de resposta", "performance")),
           ("Explicabilidade", ("explicab", "transparenc")))
HER_PENDENCIA = "Validar com o sponsor o que veio do painel como proposta, marcado no texto das seções"


def her_limpo(v):
    """Texto do painel sem negrito de markdown nem caracteres que o Word não aceita."""
    if isinstance(v, (list, tuple)):
        v = ", ".join(str(x) for x in v)
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str("" if v is None else v)).replace("**", "").strip()


def her_frase(*partes, sep=". "):
    partes = [x for x in map(her_limpo, partes) if x]
    return sep.join([p.rstrip(".") if sep == ". " else p for p in partes[:-1]] + partes[-1:])


def her_curto(texto, n=110):
    texto = re.sub(r"\s+", " ", str(texto))
    return texto if len(texto) <= n else texto[:n - 1] + "…"


def her_sem_marca(texto):
    return re.sub(r"\s*\[validar:[^\]]*\]", "", texto or "").strip()


def her_achar(base, nome=None):
    """(arquivo, dados) do painel pedido ou do mais recente da pasta. O HTML é só lido, nunca executado."""
    achados = []
    for f in os.listdir(base):
        if not f.lower().endswith((".html", ".htm")) or (nome and _n(f) != _n(os.path.basename(nome))):
            continue
        caminho = os.path.join(base, f)
        try:
            with open(caminho, encoding="utf-8-sig") as arq:
                m = re.search(r'<script[^>]*id="solucao-data"[^>]*>([\s\S]*?)</script>', arq.read())
            dados = json.loads(m.group(1)) if m else None
        except (OSError, ValueError):
            dados = None
        if isinstance(dados, dict) and dados.get("formato") == "solucao-2" and isinstance(dados.get("meta"), dict):
            achados.append((os.path.getmtime(caminho), f, dados))
    if not achados:
        raise FileNotFoundError((f'"{nome}" não é um painel da solução ou não está' if nome else
                                 "nenhum painel da solução está") + " nesta conversa: peça o HTML do painel")
    return max(achados, key=lambda a: a[0])[1:]


class HerancaPainel:
    """O que sai do painel, item a item, já no formato do pedido de gravação, e as lacunas por quem responde."""

    def __init__(self, arquivo, dados):
        self.arquivo, self.dados, self.meta = arquivo, dados, dados["meta"]
        self.itens, self.lacunas, self.pendencias, self.fica = [], [], [], []
        self.registros = [r for r in dados.get("registros") or [] if isinstance(r, dict) and r.get("id")]
        self.vizinhos = {r["id"]: set() for r in self.registros}
        for r in self.registros:
            for v in r.get("vinculos") or []:
                if v in self.vizinhos:
                    self.vizinhos[r["id"]].add(v)
                    self.vizinhos[v].add(r["id"])
        porte = re.search(r"\b(p|m|g|pequeno|medio|grande)\b", _n(her_limpo(self.meta.get("porte"))))
        self.porte = porte.group(1)[0].upper() if porte else ""
        self.revisao = f"r{int(re.sub(r'[^0-9]', '', str(self.meta.get('revisao') or 0)) or 0):02d}"
        self.montar()

    # ---- consulta aos registros
    def de(self, classe):
        return [r for r in self.registros if (r["id"].split("-")[0] if "-" in r["id"] else "R") == classe]

    def lig(self, item, classe):
        return [r for r in self.de(classe) if r["id"] in self.vizinhos[item["id"]]]

    def estado(self, registros):
        """confirmado, validar (proposta que o sponsor decide) ou conferir (o PM confere na conversa)."""
        if any(r.get("estado") == "hipotese" or (r["id"].startswith("BEN") and r.get("estado") != "confirmado")
               for r in registros):
            return "validar"
        return "confirmado" if registros and all(r.get("estado") == "confirmado" for r in registros) else "conferir"

    @staticmethod
    def nome(r):
        return her_limpo(r.get("titulo") or r.get("papel") or r.get("texto") or r["id"])

    # ---- o que entra
    def campo(self, sid, rotulo, texto, de=(), falta=None, quem="PM", opcao=False):
        texto = her_limpo(texto)
        if texto:
            self.itens.append({"tipo": "campos", "secao": sid, "rotulo": rotulo, "texto": texto, "opcao": opcao,
                               "estado": self.estado(de), "origem": [r["id"] for r in de]})
        elif falta:
            self.falta(sid, falta, quem, ("campos", rotulo))

    def linha(self, alvo, valores, de=(), faltas=None, quem="PM"):
        """Uma linha de tabela. A 1ª coluna é a chave."""
        valores = {c: her_limpo(v) for c, v in valores.items()}
        chave_col, chave = next(iter(valores.items()))
        cheios = {c: v for c, v in valores.items() if v}
        if len(cheios) > 1 or (cheios and alvo.endswith("/fora")):
            self.itens.append({"tipo": "linhas", "secao": alvo.split("/")[0], "alvo": alvo, "chave": chave,
                               "valores": cheios, "estado": self.estado(de), "origem": [r["id"] for r in de]})
        for coluna, texto in (faltas or {}).items():
            if not valores.get(coluna):
                self.falta(alvo.split("/")[0], f"{chave}: {texto}", quem, ("linhas", alvo, chave, coluna))

    def falta(self, sid, texto, quem="PM", alvo=None):
        self.lacunas.append({"secao": sid, "texto": texto, "quem": quem, "alvo": alvo})

    def montar(self):
        m, sp = self.meta, "Sponsor"
        nome = self.nome
        projeto = her_limpo(m.get("projeto"))
        asis = self.dados.get("asis") or {}
        mapa = f"Mapa AS IS {her_limpo(asis.get('projeto'))} v{asis.get('versao') or 1}" if asis else ""

        # painel e pessoas
        if projeto:
            self.itens.append({"tipo": "painel", "secao": "painel", "rotulo": "Produto", "texto": projeto,
                               "estado": "conferir", "origem": ["meta"]})
        self.falta("painel", "tipo: produto novo ou evolução", alvo=("painel", "Tipo"))
        if self.porte:
            self.itens.append({"tipo": "painel", "secao": "painel", "rotulo": "Porte", "texto": self.porte,
                               "estado": "conferir", "origem": ["meta"]})
        else:
            self.falta("painel", "porte (P, M ou G), com o motivo", "Revisor do gate", ("painel", "Porte"))
        for papel, chave in (("Sponsor", "sponsor"), ("PM", "pm")):
            if her_limpo(m.get(chave)):
                self.itens.append({"tipo": "pessoas", "secao": "pessoas", "rotulo": papel,
                                   "texto": her_limpo(m.get(chave)), "estado": "conferir", "origem": ["meta"]})
            else:
                self.falta("pessoas", f"{papel}: nome", alvo=("pessoas", papel))
        self.falta("pessoas", "Revisor do gate: nome", alvo=("pessoas", "Revisor do gate"))

        # 01 Dor
        pessoas = [p for p in self.de("PER") if her_limpo(p.get("papel") or p.get("titulo"))]
        papel_de = lambda p: her_limpo(p.get("papel") or p.get("titulo"))
        self.falta("01.1", "problema ou oportunidade, sem citar a solução", sp, ("campos", "Problema ou oportunidade"))
        self.falta("01.1", "por que agora: o gatilho, com data ou evento", sp, ("campos", "Por que agora"))
        self.falta("01.1", "prioridade estratégica", sp, ("campos", "Prioridade estratégica"))
        self.campo("01.1", "Quem sente a dor", "; ".join(
            papel_de(p) + (f" ({her_limpo(p['quantos'])})" if p.get("quantos") else "") for p in pessoas if p.get("hoje")),
            [p for p in pessoas if p.get("hoje")], falta="quem sente a dor e quantos são")
        ordem = lambda d: ({"agora": 0, "depois": 1}.get(d.get("onda"), 2),
                           int(d["ordem"]) if str(d.get("ordem") or "").isdigit() else 99)
        dores = sorted(self.de("DOR"), key=ordem)
        for p in pessoas:
            if p.get("hoje"):
                dor = next((d for d in dores if _n(her_limpo(d.get("papel"))) == _n(papel_de(p))), None)
                self.linha("01.2/personas", {"Persona": papel_de(p), "Volume": p.get("quantos"),
                                             "Como faz hoje": p.get("hoje"), "Principal dor": nome(dor) if dor else "",
                                             "Evidência": her_frase(p.get("fonte"), mapa if p.get("fonte") else "",
                                                                    sep=" · ")},
                           [p], faltas={"Volume": "volume", "Principal dor": "principal dor"})
        if not pessoas:
            self.falta("01.2", "personas, volume e como fazem hoje")
        numeros, vistos = {"Financeira": [], "Operacional": []}, set()
        for o in self.de("OBJ"):
            valor, indicador = her_limpo(o.get("hoje")), her_limpo(o.get("indicador") or nome(o))
            if re.search(r"\d", valor) and _n(valor) not in vistos:
                vistos.add(_n(valor))
                numeros["Financeira" if "R$" in valor + indicador else "Operacional"].append(
                    (f"{indicador}: {valor}", her_limpo(o.get("fonte")), o))
        for dimensao, linhas in numeros.items():
            if linhas:
                self.linha("01.3/dimensoes", {"Dimensão": dimensao, "Indicador atual": "\n".join(x[0] for x in linhas),
                                              "Fonte": "\n".join(dict.fromkeys(x[1] for x in linhas if x[1]))},
                           [x[2] for x in linhas], faltas={"Fonte": "fonte do número"}, quem=sp)
        if not numeros["Financeira"] and not numeros["Operacional"]:
            self.falta("01.3", "pelo menos um número de hoje, com unidade e fonte", sp)
        alternativas = self.de("ALT")
        if self.porte != "P":
            self.falta("01.4", "hipótese: se [capacidade], [usuário] conseguirá [resultado], reduzindo [dor]",
                       alvo=("campos", "Hipótese"))
        rotulos = {"escolhida": "escolhida", "descartada": "descartada", "avaliar": "em avaliação"}
        self.campo("01.4", "Alternativas consideradas", "\n".join(
            f"{nome(a)}: {her_frase(rotulos.get(a.get('decisao'), 'em avaliação'), a.get('motivo'))}"
            for a in alternativas), alternativas,
            falta="alternativas, com o motivo do descarte" if self.porte == "G" else None)

        # 02 Requisitos e releases
        entregas = sorted(self.de("R"), key=lambda r: int(re.sub(r"\D", "", r["id"]) or 0))
        principais = [r for r in entregas if r.get("tipo") != "poc"]
        release = {}
        for rf in self.de("RF"):
            if rf.get("moscow") == "wont":
                continue
            postos = [principais.index(r) for r in self.lig(rf, "R") if r in principais]
            release[rf["id"]] = f"R{min(postos) + 1}" if postos else ""
            criterios = []
            for ca in self.lig(rf, "CA"):
                if all(her_limpo(ca.get(c)) for c in ("dado", "quando", "entao")):
                    criterios.append(f"dado {her_limpo(ca['dado'])}, quando {her_limpo(ca['quando'])}, "
                                     f"então {her_limpo(ca['entao'])}")
                elif her_limpo(ca.get("texto")):
                    criterios.append(her_limpo(ca["texto"]))
            aceite = ("Pronto quando: " + ("\n" + "\n".join(f"{i}) {c}" for i, c in enumerate(criterios, 1))
                                           if len(criterios) > 1 else criterios[0])) if criterios else ""
            faltas = {"Prioridade": "prioridade (Must, Should ou Could)", "Release": "release"}
            if release[rf["id"]] == "R1" or (not release[rf["id"]] and rf.get("moscow") == "must"):
                faltas["Critério de aceite"] = "critério de aceite verificável"
            texto = her_frase(rf.get("titulo"), rf.get("texto"), rf.get("excecao") and f"Exceção: {her_limpo(rf['excecao'])}")
            self.linha("02.1/rfs", {"ID": rf["id"], "A solução deverá": texto,
                                    "Prioridade": HER_MOSCOW.get(rf.get("moscow"), ""), "Release": release[rf["id"]],
                                    "Critério de aceite": aceite}, [rf], faltas=faltas)
            if rf.get("moscow") == "must" and release[rf["id"]] not in ("", "R1"):
                self.falta("02.1", f"{rf['id']}: Must fora da R1; mudar a prioridade ou a release")
            elif rf.get("moscow") == "could" and release[rf["id"]] == "R1":
                self.falta("02.1", f"{rf['id']}: Could na R1 precisa de um motivo")
        if not release:
            self.falta("02.1", "requisitos com prioridade e critério de aceite")
        for i, r in enumerate(principais, 1):
            nomes = [k for k, v in release.items() if v == f"R{i}"]
            self.linha("02.2/releases", {"Release": f"R{i}", "Objetivo": her_frase(r.get("titulo"), r.get("objetivo")),
                                         "RFs incluídos": ", ".join(nomes), "Critério de saída": r.get("sucesso"),
                                         "Data-alvo": ""}, [r],
                       faltas={"RFs incluídos": "requisitos incluídos", "Critério de saída": "critério de saída",
                               "Data-alvo": "data-alvo"}, quem=sp)
        if not principais:
            self.falta("02.2", "releases: o que entra na R1 e o que fica para depois", sp)
        for rn in self.de("RN"):
            if her_limpo(rn.get("formula")):
                self.linha("02.3/indicadores", {"Indicador": nome(rn), "Fórmula e janela": rn.get("formula"),
                                                "Referência para conferir": "", "Dono": rn.get("dono")}, [rn],
                           faltas={"Referência para conferir": "relatório para conferir", "Dono": "dono"}, quem=sp)
        sem_formula = [r["id"] for r in self.de("RN") if not her_limpo(r.get("formula"))]
        if sem_formula:
            self.fica.append(f"regras de negócio sem fórmula ({', '.join(sem_formula)}): citar nos RFs, se valerem")
        grupos = {}
        for r in self.de("RNF"):
            texto = _n(f"{her_limpo(r.get('categoria'))} {her_limpo(r.get('titulo'))}")
            chave = next((c for c, marcas in HER_NFR if any(x in texto for x in marcas)), None)
            if chave:
                grupos.setdefault(chave, []).append(r)
            else:
                self.fica.append(f"{r['id']} {nome(r)}: sem categoria da 02.4")
        for chave, rs in grupos.items():
            self.linha("02.4/nfr", {"Requisito": chave, "Esperado": "\n".join(her_frase(r.get("titulo"), r.get("texto"))
                                                                              for r in rs),
                                    "Como verificar": "\n".join(her_limpo(r.get("verificar")) for r in rs if r.get("verificar"))},
                       rs, faltas={"Como verificar": "como verificar"})
        for chave in ("Frequência de atualização", "Perfis de acesso"):
            if chave not in grupos:
                self.falta("02.4", chave.lower(), alvo=("linhas", "02.4/nfr", chave, "Esperado"))
        com_dado = set()
        for d in self.de("D"):
            usos = [rf for rf in self.lig(d, "RF") if rf["id"] in release]
            if d.get("destino") == "aposentar" or not usos:
                continue
            com_dado.update(rf["id"] for rf in usos)
            rels = sorted({release[rf["id"]] for rf in usos if release[rf["id"]]})
            self.linha("02.5/dados", {"ID": d["id"], "Informação": her_frase(nome(d), d.get("precisa") or d.get("texto"), sep=": "),
                                      "Para qual RF": ", ".join(rf["id"] for rf in usos), "Principais campos": d.get("campos"),
                                      "Frequência": d.get("atualizacao"), "Histórico": "", "Release": rels[0] if rels else ""},
                       [d], faltas={"Principais campos": "principais campos", "Frequência": "frequência",
                                    "Histórico": "desde quando precisa do histórico"})
            self.linha("C/origem", {"ID": d["id"], "Onde existe hoje": d.get("onde") or d.get("tipo"),
                                    "Dono do dado": d.get("dono")}, [d])
        sem = [k for k, v in release.items() if v == "R1" and k not in com_dado]
        if not com_dado:
            self.falta("02.5", "dados necessários para os requisitos da R1")
        elif sem:
            self.falta("02.5", f"{', '.join(sem)}: depende de algum dado?")
        fora = [(r, r.get("racional")) for r in self.de("RF") if r.get("moscow") == "wont"]
        fora += [(d, d.get("racional")) for d in self.de("DOR") if d.get("onda") == "fora"]
        for r, motivo in fora:
            self.linha("02.6/fora", {"Item": nome(r), "Motivo": motivo, "Reavaliar quando": ""}, [r],
                       faltas={"Motivo": "motivo de ficar fora"}, quem=sp)
        self.falta("02.6", "quando reavaliar cada item fora do escopo" if fora else "o que fica fora do escopo, com o motivo", sp)

        # 03 Solução e benefícios
        self.campo("03.1", "O que a solução faz", m.get("resumo"), falta="o que a solução faz")
        self.falta("03.1", "tipo de produto", alvo=("campos", "Tipo de produto"))
        self.falta("03.1", "decisão ou processo apoiado", alvo=("campos", "Decisão ou processo apoiado"))
        self.falta("03.1", "onde, quando e com que frequência será usada", alvo=("campos", "Onde e como é consumida"))
        passos = sorted((t for t in self.de("TB") if t.get("mudanca") != "removida"),
                        key=lambda t: int(t["ordem"]) if str(t.get("ordem")).isdigit() else 99)
        self.campo("03.2", "Jornada TO-BE", "\n".join(
            f"{i}. {her_frase(t.get('papel'), nome(t), sep=': ')}{'. ' + her_limpo(t['depois']) if t.get('depois') else ''}"
            for i, t in enumerate(passos, 1)), passos, falta="jornada futura" if self.porte == "G" else None)
        if (self.dados.get("prototipo") or {}).get("arquivo"):
            self.campo("03.2", "Protótipo", "Protótipo navegável, na aba Protótipo do painel da solução")
        testados = [p for p in self.de("PT") if p.get("teste") in ("passou", "falhou")]
        if testados:
            self.campo("03.2", "Teste com usuários", "Sim", testados, opcao=True)
            self.campo("03.2", "Aprendizados", "\n".join(her_frase(f"{nome(p)} ({p['teste']})", p.get("resultado"), sep=": ")
                                                         for p in testados), testados)
        elif self.porte == "G":
            self.falta("03.2", "teste do protótipo com usuários", alvo=("campos", "Teste com usuários"))
        total, nao_fin, em_reais = [0] * 5, [], []
        dinheiro = lambda n: "R$ " + (f"{n:,.2f}" if n % 1 else f"{n:,.0f}").replace(",", "_").replace(".", ",").replace("_", ".")
        for b in self.de("BEN"):
            objetivos = self.lig(b, "OBJ")
            herda = lambda c: next((her_limpo(o.get(c)) for o in [b] + objetivos if her_limpo(o.get(c))), "")
            unidade, anos = her_limpo(b.get("unidade")), b.get("anos")
            numericos = isinstance(anos, list) and len(anos) == 5 and all(type(n) in (int, float) for n in anos)
            reais = bool(re.match(r"(R\$|reais)", unidade, re.I))
            rels = sorted({f"R{principais.index(r) + 1}" for r in self.lig(b, "R") if r in principais})
            self.linha("03.3/kpis", {"KPI": nome(b),
                                     "Tipo": "Produtividade" if re.match(r"(h|hora|horas)\b", unidade, re.I) else "",
                                     "Baseline": herda("hoje"), "Meta e prazo": herda("meta"),
                                     "Método e responsável": her_frase(b.get("formula"), b.get("dono") and f"Responsável: {her_limpo(b['dono'])}"),
                                     "Release": ", ".join(rels)}, [b],
                       faltas={"Tipo": "receita, custo, produtividade ou risco?", "Baseline": "valor de hoje",
                               "Meta e prazo": "meta e prazo", "Método e responsável": "quem mede"}, quem=sp)
            if reais and numericos and b.get("estado") == "confirmado":
                em_reais.append(b)
                total = [t + n for t, n in zip(total, anos)]
                self.linha("03.3/valores", {"KPI": nome(b), **{f"Ano {i}": dinheiro(n) for i, n in enumerate(anos, 1)},
                                            "Total": dinheiro(sum(anos))}, [b])
            elif not reais:
                nao_fin.append((b, nome(b) + (f": {'; '.join(f'ano {i}: {n:g}' for i, n in enumerate(anos, 1))} ({unidade})"
                                              if numericos else "")))
        if em_reais:
            self.linha("03.3/valores", {"KPI": "TOTAL", **{f"Ano {i}": dinheiro(n) for i, n in enumerate(total, 1)},
                                        "Total": dinheiro(sum(total))}, em_reais)
        else:
            self.falta("03.3", "benefício em R$ por ano, confirmado pelo sponsor ou com fonte", sp)
        com_premissa = [b for b in self.de("BEN") if her_limpo(b.get("premissas"))]
        self.campo("03.3", "Premissas do benefício", "\n".join(f"{nome(b)}: {her_limpo(b['premissas'])}" for b in com_premissa),
                   com_premissa, falta="premissas de adoção e abrangência", quem=sp)
        self.campo("03.3", "Benefícios não financeiros", "\n".join(t for _, t in nao_fin), [b for b, _ in nao_fin])
        self.falta("03.3", "validação do sponsor, com nome e data", sp, ("campos", "Validação do sponsor"))
        self.falta("03.4", "forma de lançamento, convivência com a solução atual e dono da mudança", sp,
                   ("campos", "Forma de lançamento"))
        self.falta("03.5", "triagem de governança: dados pessoais, dono de cada dado, indicador novo e uso de IA",
                   alvo=("linhas", "03.5/triagem", "Envolve dados pessoais?", "Resposta"))

        # Anexo A
        for q in self.dados.get("pendencias") or []:
            if q.get("texto") and not q.get("resposta"):
                dono = "" if q.get("dono") == "A definir" else her_limpo(q.get("dono"))
                self.pendencias.append({"Tipo": "Pendência", "Descrição": her_limpo(q["texto"]),
                                        "Origem": f"Painel, {q.get('id', '')}".rstrip(", "), "Gate": "1",
                                        "Bloqueante": "Sim" if q.get("bloqueia") else "Não", "Dono": dono,
                                        "Prazo": her_limpo(q.get("prazo"))})
                if q.get("bloqueia") and not (dono and q.get("prazo")):
                    self.falta("A", f"{q.get('id', 'pendência')}: " + ("prazo" if dono else "dono e prazo"))
        for r in entregas + [a for a in alternativas if a.get("decisao") == "escolhida"]:
            for chave, tipo in (("riscos", "Risco"), ("risco", "Risco"), ("dependencias", "Dependência")):
                valor = r.get(chave)
                for texto in valor if isinstance(valor, list) else [valor] if valor else []:
                    self.pendencias.append({"Tipo": tipo, "Descrição": her_limpo(texto), "Origem": f"Painel, {r['id']}",
                                            "Gate": "1", "Bloqueante": "Não", "Dono": "", "Prazo": ""})
        self.fica += [f"{r['id']} (POC) {nome(r)}: critério de sucesso {her_limpo(r.get('sucesso')) or 'a definir'}"
                      for r in entregas if r.get("tipo") == "poc"]
        if release and dores:
            self.fica.append("a ligação entre cada requisito e a dor que ele resolve")


def her_situacao(atual, novo, trocar):
    """novo, igual, trocar ou diverge. Uma proposta que o painel já confirmou perde a marca [validar]."""
    if not atual:
        return "novo"
    if _n(her_sem_marca(atual)) == _n(her_sem_marca(novo)):
        return "trocar" if "[validar:" in atual and "[validar:" not in novo else "igual"
    return "trocar" if trocar else "diverge"


def her_casar(heranca, prd, pedido):
    """Compara a herança com o PRD. Devolve (pedido de gravação, relatório por item, lacunas que sobram, marcou)."""
    validas = set(prd["secoes"]) | {"painel", "pessoas", "A", "C"}
    fora, limpas, trocar = (set(pedido.get(c) or []) for c in ("fora", "confirmados", "atualizar"))
    desconhecidas = (fora | limpas | trocar) - validas
    if desconhecidas:
        raise ValueError(f"seção que não existe: {', '.join(sorted(desconhecidas))}")
    tabela = lambda sid, nome: ((prd["anexos"] if len(sid) == 1 else prd["secoes"]).get(sid, {}).get("tabelas", {})
                                .get(nome) or [])

    def linha_atual(alvo, chave):
        sid, _, nome = alvo.partition("/")
        for l in tabela(sid, nome):
            primeira = next(iter(l.values()), "")
            if _n(primeira) == _n(chave):
                return l
        return {}

    def valor_atual(item):
        if item["tipo"] == "painel":
            return prd["painel"].get(item["rotulo"], "")
        if item["tipo"] == "pessoas":
            return (prd["pessoas"].get(item["rotulo"]) or {}).get("Nome", "")
        return prd["secoes"].get(item["secao"], {}).get("campos", {}).get(item["rotulo"], "")

    grava = {"painel": {}, "pessoas": {}, "campos": {}, "linhas": {}}
    relato, marcou = [], False
    for item in heranca.itens:
        sid = item["secao"]
        if sid in fora:
            continue
        marca = HER_VALIDAR if item["estado"] == "validar" and sid not in limpas and not item.get("opcao") else ""
        if item["tipo"] != "linhas":
            atual, texto = valor_atual(item), item["texto"] + marca
            situacao = her_situacao(atual, texto, sid in trocar)
            if situacao in ("novo", "trocar"):
                if item["tipo"] == "painel":
                    grava["painel"][item["rotulo"]] = texto
                elif item["tipo"] == "pessoas":
                    grava["pessoas"][item["rotulo"]] = {"Nome": texto}
                else:
                    grava["campos"].setdefault(sid, {})[item["rotulo"]] = texto
                marcou = marcou or bool(marca)
            relato.append((item, item["rotulo"], item["texto"], {situacao}, atual if situacao == "diverge" else ""))
            continue
        existente, valores, situacoes, divergentes = linha_atual(item["alvo"], item["chave"]), {}, set(), []
        colunas = list(item["valores"].items())
        for i, (coluna, valor) in enumerate(colunas):
            if i == 0:
                continue
            valor += marca if i == 1 else ""
            atual = existente.get(coluna, "")
            situacao = her_situacao(atual, valor, sid in trocar)
            situacoes.add(situacao)
            if situacao in ("novo", "trocar"):
                valores[coluna] = valor
            elif situacao == "diverge":
                divergentes.append(f"{coluna}: {atual}")
        if not situacoes:   # só a chave, como um item fora do escopo sem motivo
            situacoes = {"igual" if existente else "novo"}
            if not existente:
                valores = {}
        if valores or (not existente and situacoes == {"novo"}):
            grava["linhas"].setdefault(item["alvo"], []).append({colunas[0][0]: colunas[0][1], **valores})
            marcou = marcou or bool(marca)
        relato.append((item, item["chave"], " | ".join(v for _, v in colunas[1:]), situacoes, "; ".join(divergentes)))

    ja = [_n(l.get("Descrição", "")) for l in tabela("A", "pendencias")]
    usados = [l.get("ID", "") for l in tabela("A", "pendencias")]
    pendencias = []
    extra = [{"Tipo": "Pendência", "Descrição": HER_PENDENCIA, "Origem": "Painel", "Gate": "1", "Bloqueante": "Sim",
              "Dono": her_limpo(heranca.meta.get("sponsor")) or "Sponsor", "Prazo": ""}] if marcou else []
    for p in [] if "A" in fora else heranca.pendencias + extra:
        if _n(p["Descrição"]) in ja:
            continue
        ja.append(_n(p["Descrição"]))
        prefixo = "R" if p["Tipo"] == "Risco" else "P"
        n = 1 + max([int(x[2:]) for x in usados if re.fullmatch(rf"{prefixo}-\d+", x or "")] or [0])
        usados.append(f"{prefixo}-{n:02d}")
        pendencias.append({"ID": f"{prefixo}-{n:02d}", **p})
    if pendencias:
        grava["pendencias"] = pendencias

    def respondida(lacuna):
        alvo = lacuna["alvo"]
        if not alvo:
            return False
        if alvo[0] == "painel":
            return bool(prd["painel"].get(alvo[1]))
        if alvo[0] == "pessoas":
            return bool((prd["pessoas"].get(alvo[1]) or {}).get("Nome"))
        if alvo[0] == "campos":
            return bool(prd["secoes"].get(lacuna["secao"], {}).get("campos", {}).get(alvo[1]))
        return bool(linha_atual(alvo[1], alvo[2]).get(alvo[3]))
    lacunas = [l for l in heranca.lacunas if l["secao"] not in fora and not respondida(l)]
    return {k: v for k, v in grava.items() if v}, relato, lacunas, marcou


def prd_herdar(base, pedido):
    """Prévia (padrão) ou gravação ("gravar": true) do que o painel responde."""
    try:
        arquivo, dados = her_achar(base, pedido.get("arquivo"))
        origem = _prd_arquivo(base, pedido["base"]) if pedido.get("base") else _prd_template()
        prd = ler_prd(origem)
        heranca = HerancaPainel(arquivo, dados)
        grava, relato, lacunas, _ = her_casar(heranca, prd, pedido)
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"NADA FOI GRAVADO: {e.args[0] if e.args else e}")
        return 1
    decidido = bool((prd["gates"].get("1") or {}).get("Decisão"))
    projeto = her_limpo(heranca.meta.get("projeto"))
    produto = prd["painel"].get("Produto", "")
    print(f"HERANÇA: painel {projeto} {heranca.revisao} ({arquivo}) → "
          + (os.path.basename(origem) if pedido.get("base") else "PRD novo, a partir do template"))
    if produto and _n(produto) != _n(projeto):
        print(f'ATENÇÃO: o PRD é de "{produto}". Confirme com o usuário que o painel é do mesmo produto antes de gravar.')
    if decidido:
        print("ATENÇÃO: o Gate 1 já foi decidido. O PRD é a referência; isto é só comparação e não será gravado.")
        if pedido.get("gravar"):
            print("NADA FOI GRAVADO: o Gate 1 já foi decidido, e o PRD passou a ser a referência. Leve a diferença ao "
                  "revisor; depois da assinatura, use um pedido de mudança")
            return 1
    if not pedido.get("gravar") or decidido:
        print("✓ confirmado no painel · ? a conferir com o PM · ! proposta, entra com [validar: sponsor] · "
              "= já igual no PRD · ≠ diverge, o PRD fica como está até o usuário escolher")
        secao, ordem = None, list(dict.fromkeys(x[0]["secao"] for x in relato))
        for item, rotulo, texto, situacoes, atual in sorted(relato, key=lambda x: ordem.index(x[0]["secao"])):
            if item["secao"] != secao:
                secao = item["secao"]
                print(f"[{secao}]")
            sinal = "≠" if "diverge" in situacoes else "=" if situacoes == {"igual"} else \
                {"confirmado": "✓", "validar": "!", "conferir": "?"}[item["estado"]]
            origens = f" ({', '.join(item['origem'][:4])})" if item["origem"] and item["origem"][0] not in (rotulo, "meta") else ""
            print(f"  {sinal} {her_curto(rotulo, 45)}{origens}: {her_curto(texto)}"
                  + (f"  || NO PRD: {her_curto(atual)}" if atual else ""))
        if grava.get("pendencias"):
            print("[A]")
            for p in grava["pendencias"]:
                print(f"  + {p['ID']} {p['Tipo']}{' bloqueante' if p['Bloqueante'] == 'Sim' else ''}: "
                      f"{her_curto(p['Descrição'])} · {p['Dono'] or 'sem dono'} · {p['Prazo'] or 'sem prazo'}")
    print("O PAINEL NÃO RESPONDE (pergunte só isto para o Gate 1):" if lacunas else "O painel responde tudo o que o Gate 1 pede.")
    for quem in dict.fromkeys(l["quem"] for l in lacunas):
        print(f"  {quem}: " + "; ".join(f"{l['secao']} {l['texto']}" for l in lacunas if l["quem"] == quem))
    if heranca.fica:
        print("FICA NO PAINEL, SEM CAMPO NO PRD: " + "; ".join(heranca.fica))
    if not pedido.get("gravar") or decidido:
        n = sum(len(grava.get(k, {})) for k in ("painel", "pessoas", "pendencias")) + \
            sum(len(v) for v in grava.get("campos", {}).values()) + sum(len(v) for v in grava.get("linhas", {}).values())
        print(f"Nada foi gravado: {n} itens prontos. Depois da confirmação do usuário, rode de novo com \"gravar\": true.")
        return 0
    for chave in ("painel", "pessoas"):
        grava[chave] = {**grava.get(chave, {}), **(pedido.get(chave) or {})}
    for sid, valores in (pedido.get("campos") or {}).items():
        grava.setdefault("campos", {}).setdefault(sid, {}).update(valores)
    for alvo, linhas in (pedido.get("linhas") or {}).items():
        grava.setdefault("linhas", {}).setdefault(alvo, []).extend(linhas)
    grava["pendencias"] = grava.get("pendencias", []) + (pedido.get("pendencias") or [])
    grava = {k: v for k, v in grava.items() if v}
    if not grava:
        print("Nada a gravar: o PRD já tem o que o painel traz.")
        return 0
    vigente = prd["painel"].get("Versão vigente", "") if pedido.get("base") else ""
    m = re.fullmatch(r"(\d+)\.(\d+)", vigente.strip())
    numero = (pedido.get("versao") or {}).get("numero") or (f"{m.group(1)}.{int(m.group(2)) + 1}" if m else "0.1")
    tocadas = list(dict.fromkeys(list(grava.get("campos", {})) + [a.split("/")[0] for a in grava.get("linhas", {})]
                                 + (["A"] if grava.get("pendencias") else [])))
    if not pedido.get("base") and "Produto" not in grava.get("painel", {}) and projeto:
        grava.setdefault("painel", {})["Produto"] = projeto
    grava.update({"acao": "gravar", "base": pedido.get("base"),
                  "versao": {"numero": numero, "autor": (pedido.get("versao") or {}).get("autor") or pedido.get("autor") or "",
                             "o_que_mudou": (pedido.get("versao") or {}).get("o_que_mudou")
                             or f"Herdado do painel da solução {heranca.revisao}: {', '.join(tocadas)}"}})
    return prd_gravar(base, grava)
