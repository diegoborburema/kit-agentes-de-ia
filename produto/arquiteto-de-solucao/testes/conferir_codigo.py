"""Confere o Arquiteto de Solução sem o Copilot: o painel.py, o HTML do painel, a leitura do mapa do Mapeador e os limites.

Uso, na raiz do repositório:  python produto/arquiteto-de-solucao/testes/conferir_codigo.py
Precisa do bash; com o Node instalado, compara também o script com o JavaScript do painel (as regras existem nos dois).
Tudo com dados fictícios. Sai com erro se algo falhar.
"""
import copy
import importlib.util
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent
AGENTE, RAIZ = AQUI.parent, AQUI.parents[2]
SKILLS = AGENTE / "pacote/skills"
SKILL = SKILLS / "solucao-entrega"
FERRAMENTAS = RAIZ / "ferramentas"
# O mapa vem do próprio Mapeador: se o formato dele mudar, a quebra aparece aqui.
MAPEADOR = AGENTE.parent / "mapeador-as-is"
MAPA = MAPEADOR / "testes/fixtures/mapa_devolucoes_v2.html"
sys.dont_write_bytecode = True


def modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


P = modulo("painel", SKILL / "scripts/painel.py")
HTML_MAPA = MAPA.read_text(encoding="utf-8")
BASE = json.loads(P.RE_MAPA.search(HTML_MAPA)[1])
EX = json.loads((SKILL / "assets/exemplo-painel.json").read_text(encoding="utf-8"))
FALHAS, N = [], 0


def ok(cond, nome, extra=""):
    global N
    N += 1
    if not cond:
        FALHAS.append(nome)
        print(f"  FALHOU  {nome} {str(extra)[:1500]}")


def comando():
    """O comando como está no SKILL.md, para testar exatamente o que o agente vai rodar."""
    md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    return re.search(r"^(python \"\$\(find .+?\)\") '", md, re.M)[1]


class Sala:
    """Uma conversa: pasta de trabalho vazia e a skill numa pasta com outro nome, como no Agent Builder."""

    def __init__(self):
        self.raiz = pathlib.Path(tempfile.mkdtemp())
        self.dados = self.raiz / "dados"
        self.dados.mkdir()
        shutil.copytree(SKILL, self.raiz / "skills/x1-solucao-entrega", ignore=shutil.ignore_patterns("__pycache__"))
        self.cmd = comando().replace("find / ", f"find {self.raiz} ").replace("python ", f"{sys.executable} ", 1)

    def rodar(self, pedido, cru=False):
        txt = pedido if cru else "'" + json.dumps(pedido, ensure_ascii=False).replace("'", "\\u0027") + "'"
        r = subprocess.run(["bash", "-c", f"{self.cmd} {txt}"], capture_output=True, text=True,
                           env=dict(os.environ, SOLUCAO_PASTA=str(self.dados)), timeout=60)
        self.codigo = r.returncode
        return r.stdout + r.stderr

    def painel(self, saida):
        return P.ler_arquivo(re.search(r"^GRAVADO: (.+?\.html)", saida, re.M)[1])

    def por_mapa(self, nome, mapa):
        texto = json.dumps(mapa, ensure_ascii=False).replace("<", "\\u003c")
        html = P.RE_MAPA.sub(lambda m: f'<script id="map-data" type="application/json">{texto}</script>', HTML_MAPA, count=1)
        (self.dados / nome).write_text(html, encoding="utf-8")


def reg(dados, chave):
    return next((r for r in dados["registros"] if r["id"] == chave), None)


DOR = "Lote semanal adiciona até 7 dias ao lead time"
B1 = {"meta": {"manchete": "Do pedido ao crédito", "resumo": "Custa R$ 5 `crase` $(date) 100% \"aspas\" d’água\nlinha 2 </script>"},
      "registros": [
          {"id": "DOR-01", "de": DOR, "titulo": "Crédito espera o lote", "impacto": "alto", "urgencia": "alta", "onda": "agora", "ordem": 1,
           "racional": "Maior espera", "beneficio": "7 dias a menos", "vinculos": ["OBJ-01"]},
          {"id": "OBJ-01", "titulo": "Creditar mais rápido", "indicador": "Dias", "hoje": "24", "meta": "10"},
          {"id": "RF-01", "titulo": "Liberar todo dia", "moscow": "must", "racional": "Sem isso a DOR-01 continua", "vinculos": ["DOR-01"]}],
      "pendencias": [{"texto": "O ERP permite leitura diária das entradas?", "dono": "TI", "bloqueia": True}]}


def teste_comandos():
    print("1. Comandos, pelo bash")
    s = Sala()
    ok("Não há painel nesta conversa" in s.rodar({"acao": "ler"}) and s.codigo == 0, "ler sem painel")
    ok("ERRO" in s.rodar({"acao": "novo", "bloco": {}}) and s.codigo == 1, "novo sem projeto nem mapa é recusado")
    t = s.rodar({"acao": "novo", "projeto": "Sem Mapa", "bloco": {"registros": [{"id": "DOR-01", "titulo": "Fila"}]}})
    ok("GRAVADO" in t and "Solução Sem Mapa r01.html" in t and "ENTREGAR 1 ARQUIVO" in t, "novo sem mapa", t)

    s = Sala()
    shutil.copy(MAPA, s.dados / "mapa.html")
    ok("Mapa AS-IS encontrado: mapa.html" in s.rodar({"acao": "ler"}), "ler acha o mapa")
    t = s.rodar({"acao": "novo", "bloco": B1})
    d = s.painel(t)["painel"]
    ok(d["meta"]["resumo"] == B1["meta"]["resumo"], "texto especial chega inteiro", d["meta"])
    r = reg(d, "DOR-01")
    ok(r["texto"] == DOR and r["asis"] == ["F3"] and r["urgencia"] == "alto", "\"de\" completa a dor do mapa", r)
    ok(sum(x["texto"] == DOR for x in d["registros"] if x["id"].startswith("DOR")) == 1, "sem dor repetida")
    ok(len({x["id"] for x in d["registros"]}) == len(d["registros"]), "ids únicos")
    ok("já existe um painel" in s.rodar({"acao": "novo", "bloco": B1}), "novo não passa por cima")
    t = s.rodar({"acao": "atualizar", "resumo": "critério", "bloco": {"registros": [{"id": "CA-01", "dado": "a", "quando": "b", "entao": "c", "vinculos": ["RF-01"]}]}})
    ok("r02.html" in t and "CA-01 novo" in t, "atualizar grava a revisão seguinte", t)
    antes = sorted(p.name for p in s.dados.iterdir())
    t = s.rodar({"acao": "atualizar", "bloco": {"registros": [{"id": "RF1", "titulo": "x"}]}})
    ok("NÃO GRAVADO" in t and s.codigo == 1 and sorted(p.name for p in s.dados.iterdir()) == antes, "id inválido não grava", t)
    t = s.rodar({"acao": "atualizar", "bloco": {"registros": [{"id": "RF-01", "moscow": "urgente", "cor": "azul", "vinculos": ["DOR-01", "CA-99"]}]}})
    r = reg(s.painel(t)["painel"], "RF-01")
    ok("GRAVADO" in t and r["moscow"] == "must" and r["outros"] == {"moscow": "urgente", "cor": "azul"} and "CA-99" in t, "o que não cabe vai para outros, com aviso", (r, t))
    ok('"RF-01"' in s.rodar({"acao": "ver", "itens": ["RF"]}), "ver por tipo")
    ok("GRAVADO" in s.rodar({"acao": "prompt"}), "prompt")
    ok("PEDIDO INVÁLIDO" in s.rodar('{"acao": "ler"}', cru=True) and s.codigo == 1, "pedido sem aspas simples")
    ok("partido em 2" in s.rodar("'{\"acao\":' '\"ler\"}'", cru=True), "pedido em dois pedaços")
    ok("JSON quebrado" in s.rodar("'{\"acao\": \"ler\",'", cru=True), "JSON quebrado")
    ok("PEDIDO INVÁLIDO" in s.rodar({"acao": "xis"}), "ação desconhecida")
    pedido = s.dados / "pedido.json"
    pedido.write_text('{"acao": "ler"}', encoding="utf-8")
    ok("PAINEL:" in s.rodar(f"'{pedido}'", cru=True), "pedido em arquivo continua aceito")
    t = subprocess.run(["bash", "-c", comando().replace("find / ", "find /home/nada ").replace("python ", f"{sys.executable} ", 1) + " '{}'"], capture_output=True, text=True)
    ok("can't find '__main__'" in t.stderr or "can't open file" in t.stderr, "script ausente dá o erro descrito nas instruções", t.stderr)
    grande = {"registros": [{"id": f"RF-{i}", "titulo": f"Requisito {i}", "texto": "x" * 900} for i in range(10, 130)]}
    ok("GRAVADO" in s.rodar({"acao": "atualizar", "bloco": grande}), "bloco de 100 mil caracteres")
    partes = [s.rodar({"acao": "ler", "parte": i}) for i in (1, 2)]
    ok("(parte 1 de" in partes[0] and max(map(len, partes)) < 9300, "saída longa sai em partes", [len(x) for x in partes])


def teste_prototipo():
    print("2. Protótipo e exemplo")
    s = Sala()
    t = s.rodar({"acao": "exemplo"})
    lido = s.painel(t)
    ok(lido["painel"] == EX["painel"] and lido["prototipo"] == EX["prototipo"], "exemplo sai inteiro", t)
    ok("Não há painel" in s.rodar({"acao": "ler"}), "o exemplo não se mistura com o projeto da conversa")
    ok("não há painel" in s.rodar({"acao": "prototipo", "arquivo": "app.js"}), "protótipo sem painel é recusado")
    (s.dados / "p.json").write_text(json.dumps(EX["painel"], ensure_ascii=False), encoding="utf-8")
    shutil.copy(SKILLS / "solucao-prototipo/assets/exemplo-app.js", s.dados / "app.js")
    t = s.rodar({"acao": "prototipo", "arquivo": "app.js", "bloco": {"registros": [{"id": "PT-09", "titulo": "Novo", "teste": "nao testado"}]}})
    lido = s.painel(t)
    ok("GRAVADO" in t and "requisitos não citados" not in t and "id=\"app\"" in lido["prototipo"] or "App({" in lido["prototipo"], "protótipo montado com o kit", t)
    ok(lido["painel"]["prototipo"]["versao"] == "p02" and reg(lido["painel"], "PT-09")["teste"] == "nao_testado", "a versão do protótipo sobe", lido["painel"]["prototipo"])
    ok("é um painel ou um mapa" in s.rodar({"acao": "prototipo", "arquivo": pathlib.Path(lido["arquivo"]).name}), "painel não entra como protótipo")


def mapa_v(versao, revisao, **k):
    return dict(copy.deepcopy(BASE), meta=dict(BASE["meta"], versao=versao, revisao=revisao), **k)


def teste_mapeador():
    print("3. Conversa com o Mapeador")
    d = P.vazio("X")
    P.importar_mapa(d, {"mapa": BASE})
    n = {c: sum(P.tipo(r["id"]) == c for r in d["registros"]) for c in ("DOR", "PER", "D", "RN")}
    dores = sum(len(e.get("dores") or []) for f in BASE["fluxos"] for e in f["etapas"] if e.get("status") not in ("gap", "fut")) + \
        sum(len(x.get("dores") or []) for x in BASE["personas"] + BASE["sistemas"])
    ok(n == {"DOR": dores, "PER": len(BASE["personas"]), "D": len(BASE["sistemas"]), "RN": len(BASE["regras"])}, "importa dores, papéis, bases e regras", n)

    # criticidade e medidas: a mesma leitura do Mapeador, atividade por atividade
    M = modulo("mapa_as_is", MAPEADOR / "pacote/skills/mapa-codigo/scripts/mapa_as_is.py")
    et = {e["id"]: e for f in BASE["fluxos"] for e in f["etapas"]}
    for e in (e for f in d["asis"]["fluxos"] for e in f["etapas"]):
        esperado = M.critica_de(et[e["id"]])
        ok(e["critica"] == ("" if esperado == "nao" else esperado), f"criticidade de {e['id']} igual à do Mapeador", (e["critica"], esperado))
        for k, _, _ in M.MEDIDAS:
            m = M.medida_de(et[e["id"]], k)
            ok(not m["valor"] or m["base"] == "nao_sabemos" or m["valor"] in e["medidas"], f"medida {k} de {e['id']}", e["medidas"])
    ok(any(e["critica"] == "sim" and "(estimado)" in e["medidas"] for f in d["asis"]["fluxos"] for e in f["etapas"]), "o mapa de teste tem crítica medida")
    ok(P.medidas_do_mapa({"medidas": {"espera": {"base": "não sabemos"}, "volume": {"valor": 0, "base": "medida"}}}) == "espera: não sabemos · volume: 0 (medido)", "base das medidas")
    ok(P.medidas_do_mapa({"esforco": "10 min", "volume": "9"}) == "execução: 10 min · volume: 9", "mapa antigo, só com o texto")

    # aceite
    aceites = [{"quem": "Fernanda", "versao": 1, "data": "2026-12-01", "mudou": True}, {"quem": "Elisa", "versao": 2, "data": "2026-12-20", "ressalvas": "a alçada fecha em janeiro"}]
    s = Sala()
    s.por_mapa("m.html", mapa_v(2, 1, aceites=aceites))
    t = s.rodar({"acao": "novo", "bloco": {}})
    a = s.painel(t)["painel"]["asis"]["aceites"]
    ok(len(a) == 1 and "Elisa" in a[0] and "com ressalvas: a alçada" in a[0], "aceite que caiu não vale; o que vale traz as ressalvas", a)
    ok("Fernanda" in t and "deixou de valer" in t, "avisa que o aceite caiu", t)
    t = s.rodar({"acao": "ler"}) + s.rodar({"acao": "ler", "parte": 2})
    ok("Aceite do AS-IS: Elisa" in t and "CRÍTICA · execução: " in t, "ler mostra aceite, criticidade e medidas", t)

    # quem responde a pergunta que bloqueia
    donos = {p["texto"]: p["dono"] for p in d["pendencias"]}
    papeis = {p["id"]: p["nome"] for p in BASE["personas"]}
    esperados = {i["texto"]: i.get("quem") or g.get("quem") for g in BASE["perguntas"] for i in g["itens"] if i.get("bloqueia") and not i.get("resposta")}
    ok(set(donos) == set(esperados) and donos, "toda pergunta que bloqueia vira pendência", donos)
    ok(all(donos[x] == papeis.get(q, donos[x]) for x, q in esperados.items()), "a pendência leva o papel que responde", donos)
    m = {"personas": [{"id": "cap", "nome": "Analista"}], "pessoas": [{"id": "p1", "nome": "Ana", "persona": "cap"}, {"id": "p2", "nome": "Bia", "cargo": "Gerente"}, {"id": "p3", "nome": "Caio"}],
         "perguntas": [{"quem": "p1", "itens": [{"texto": "a", "bloqueia": True}, {"texto": "b", "bloqueia": True, "quem": ["p2", "cap"]}, {"texto": "c", "bloqueia": True, "quem": "p3"}, "solta", {"texto": "d", "bloqueia": True, "resposta": "ok"}]}]}
    ok([p["dono"] for p in P.perguntas_que_bloqueiam(m)] == ["Analista", "Gerente e Analista", "Negócio (AS-IS)"], "papel no lugar do nome da pessoa", P.perguntas_que_bloqueiam(m))

    # mais de uma versão na conversa
    s = Sala()
    s.por_mapa("Mapa v2 r01.html", mapa_v(2, 1))
    s.por_mapa("Mapa v1 r05.html", mapa_v(1, 5))
    ok("v2 importado" in s.rodar({"acao": "novo", "bloco": B1}), "v2 r01 vale mais que v1 r05")

    # mapa novo no meio do caminho
    v3 = mapa_v(3, 1)
    v3["fluxos"][0]["etapas"][0]["dores"].append({"texto": "Cliente liga duas vezes para confirmar o registro", "impacto": "medio"})
    v3["fluxos"][0]["etapas"][0]["titulo"] = "Recebe e registra a solicitação"
    t = s.rodar({"acao": "atualizar", "bloco": {"registros": [{"id": "DOR-02", "de": ["Recebe a lista de devoluções aptas por planilha", next(r["texto"] for r in d["registros"] if "montada manualmente" in r["texto"])], "titulo": "Lista à mão"}],
                                                "remover": [{"id": reg_por(s, "Versões conflitantes")["id"], "motivo": "sai com a planilha"}]}})
    ok("GRAVADO" in t and "unido a" in t, "une e retira dores", t)
    s.por_mapa("Mapa v3 r01.html", v3)
    t = s.rodar({"acao": "atualizar", "mapa": "Mapa v3 r01.html", "bloco": {}})
    ok(t.count("dor do AS-IS que não está no painel") == 1 and "Cliente liga duas vezes" in t, "só a dor nova é apontada; as unidas e retiradas, não", t)
    ok(s.painel(t)["painel"]["asis"]["fluxos"][0]["etapas"][0]["titulo"].startswith("Recebe e registra"), "o fluxo é trocado")

    # os dois exemplos contam a mesma história, com o formato atual do mapa
    e = EX["painel"]["asis"]["fluxos"][0]["etapas"][0]
    ok("critica" in e and "medidas" in e, "o painel de exemplo está no formato atual", e)


def reg_por(sala, trecho):
    ultimo = max((P.ler_arquivo(p) for p in sala.dados.glob("Solução*.html")), key=lambda a: a["painel"]["meta"]["revisao"])
    return next(r for r in ultimo["painel"]["registros"] if trecho in str(r.get("texto")))


def teste_regras():
    print("4. Regras do painel")
    d = copy.deepcopy(EX["painel"])
    campo = reg(d, "RF-04")
    ok("moscow" in campo["fixos"], "o exemplo tem um campo definido pelo negócio")
    n, e, m, a = P.aplicar(d, {"registros": [{"id": "RF-04", "moscow": "must", "titulo": "Outro"}]})
    ok(reg(n, "RF-04")["moscow"] == campo["moscow"] and reg(n, "RF-04")["titulo"] == "Outro" and "definido com o negócio" in str(a), "o agente não troca o que o negócio decidiu", a)
    n, e, m, a = P.aplicar(d, {"remover": ["RF-05"]})
    ok(e and n["registros"], "remover sem motivo é recusado", e)
    n, e, m, a = P.aplicar(d, {"remover": [{"id": "RF-05", "motivo": "fora"}]})
    ok(not e and not reg(n, "RF-05") and all("RF-05" not in r["vinculos"] for r in n["registros"]) and "RF-05 retirado" in n["historico"][-1]["texto"], "retirar limpa os vínculos e deixa o motivo")
    n, e, m, a = P.aplicar(d, {"decisoes": [{"texto": "Aprovado"}]})
    ok(e, "decisão sem quem decidiu é recusada")
    n, e, m, a = P.aplicar(d, {"pendencias": [{"texto": d["pendencias"][2]["texto"]}, {"id": "Q-01", "resposta": "Todas"}]})
    ok(len(n["pendencias"]) == len(d["pendencias"]) and n["pendencias"][0]["resposta"] == "Todas", "pendência repetida não duplica", n["pendencias"])
    ben = {"id": "BEN-08", "titulo": "Outro", "base": "Montagem da lista de aptas", "unidade": "h", "fonte": "f", "estado": "confirmado", "anos": [1, 1, 1, 1, 1]}
    ok(list(P.conferir(d)[1]) == ["BEN-01"], "total só do benefício confirmado", P.conferir(d)[1])
    n, *_ = P.aplicar(d, {"registros": [ben]})
    ok(P.conferir(n)[1] == {}, "a mesma base duas vezes suspende os dois totais", P.conferir(n)[1])
    ok("RF-01" in P.gerar_prompt(d) and "RF-06" not in P.gerar_prompt(d), "o prompt leva os requisitos ativos e deixa o Won't de fora")


def blocos_aleatorios(rng, d):
    ids = [r["id"] for r in d["registros"]]
    textos = [r["texto"] for r in d["registros"] if r.get("texto") and r["id"].startswith(("DOR", "D-"))] + ["nada disso existe", "x"]
    um = lambda p: rng.choice([i for i in ids if P.tipo(i) == p] + [f"{p}-0{rng.randint(1, 9)}" if p != "R" else "R4"])
    ops = [
        {"registros": [{"id": um("DOR"), "de": rng.choice([rng.choice(textos), rng.sample(textos, 2)]), "titulo": rng.choice(["Nova", None]), "onda": rng.choice(["agora", "Fora", "xis"]), "impacto": rng.choice(["alta", "medio", ""]), "ordem": rng.randint(1, 4)}]},
        {"registros": [{"id": um("DOR")}, {"id": um("DOR"), "texto": rng.choice(textos)}]},
        {"registros": [{"id": um("RF"), "moscow": rng.choice(["must", "could_have", "wont", "talvez"]), "vinculos": rng.sample(ids, 3) + ["ZZ-99"], "titulo": "R", "prioridade": rng.choice(["should", None]), "observacoes": [1]}]},
        {"registros": [{"id": um("ALT"), "atende": rng.choice([{"DOR-01": "sim", "DOR-09": "nao"}, "todas"]), "decisao": "avaliar"}, {"id": um("BM"), "tipo": rng.choice(["global", "outro"]), "status": "consultado"}]},
        {"registros": [{"id": um("TB"), "papel": rng.choice(["KAM", "Fulano", "Solução"]), "mudanca": rng.choice(["nova", "alterada", "automatica"]), "asis": rng.choice([["S1"], "S2", []]), "ordem": rng.randint(1, 9), "titulo": "T"}]},
        {"registros": [{"id": um("BEN"), "base": rng.choice(["montagem da lista de aptas", "outra"]), "anos": rng.choice([[1, 2, 3, 4, 5], [1.5, 0.1, 0.2, 0, 0], [1, 2], None, [1, 2, 3, 4, "5"]]), "unidade": "h", "fonte": "f", "estado": "confirmado", "titulo": "B"}]},
        {"registros": [{"id": um("D"), "manual": rng.choice([True, "sim", "não"]), "destino": rng.choice(["integrar", "x"]), "de": rng.choice(textos), "tratamento": "livre"}, {"id": um("RN"), "tratamento": rng.choice(["manter", "livre"])}]},
        {"registros": [{"id": um("R"), "tipo": rng.choice(["poc", "mvp", "release", "onda"]), "objetivo": "o", "titulo": "E", "vinculos": [um("RF")]}, {"id": um("PT"), "negocio": rng.choice(["aprovado", "ajustar"]), "vinculos": [um("CA")], "titulo": "P"}]},
        {"registros": [{"id": rng.choice(["RF1", "", None, "XX-01"])}, "solto"]},
        {"remover": [{"id": rng.choice(ids), "motivo": rng.choice(["m", None])}, rng.choice(ids)]},
        {"pendencias": [{"texto": rng.choice([p["texto"] for p in d["pendencias"]] + ["O ERP permite leitura diariamente das entradas?", "Nova?"]), "dono": "TI"}, {"id": rng.choice(["Q-01", "Q-9", "Q-77"]), "resposta": "Sim"}, rng.choice([{}, "x", {"id": "Q-02", "texto": "Outra"}])]},
        {"meta": {"manchete": "m", "cor": 1}, "decisoes": [{"texto": "t", "quem": rng.choice(["q", None])}], "extra": 1},
    ]
    b = {}
    for o in rng.sample(ops, rng.randint(1, 4)):
        for k, v in copy.deepcopy(o).items():
            b[k] = b[k] + v if isinstance(v, list) and k in b else {**b.get(k, {}), **v} if isinstance(v, dict) else v
    return b


def mapa_aleatorio(rng):
    m = copy.deepcopy(BASE)
    m["meta"].update(versao=rng.choice([None, 1, 2, 3]), revisao=rng.choice([None, 4]))
    for f in m["fluxos"]:
        for e in f["etapas"]:
            if rng.random() < .5:
                e.update(critica=rng.choice([True, False, "sim", "nao", "sugerida", "talvez", None]), critica_quem=rng.choice(["F", None]), status=rng.choice(["ok", "val", "doc", "gap", "fut"]),
                         medidas=rng.choice([None, {}, "x", {"execucao": "5 min", "espera": {"base": "não sabemos"}}, {"volume": {"valor": rng.choice([0, 12, " 9 ", None]), "base": rng.choice(["medida", "estimado", "chute", None])}}]),
                         esforco=rng.choice([None, "10 min"]), volume=rng.choice([None, "~9"]))
            if rng.random() < .2:
                e["dores"] = rng.choice([["Dor em texto"], [{"texto": f"Dor nova {rng.randint(1, 99)}", "impacto": "Alto"}], [{"impacto": "alto"}], None])
    pes = ["sac", "kam", "p_ana", "zz", ["p_ana", "kam"], None]
    for g in m["perguntas"]:
        for i in g["itens"]:
            i.update(bloqueia=rng.random() < .6, resposta=rng.choice([None, " ", "Sim"]), quem=rng.choice(pes))
    m["aceites"] = rng.sample([{"quem": "A", "versao": 1, "data": "2026-12-01", "mudou": True}, {"quem": "B", "versao": 2, "ressalvas": "r" * 200}, {"quem": "C"}, "solto"], rng.randint(0, 4))
    return m


def igual(a, b):
    """Compara como JSON; None e campo ausente contam como iguais, porque o JSON do navegador não guarda undefined."""
    def limpa(x):
        if isinstance(x, dict):
            return {k: limpa(v) for k, v in x.items() if v is not None}
        return [limpa(v) for v in x] if isinstance(x, list) else x
    return limpa(json.loads(json.dumps(a))) == limpa(json.loads(json.dumps(b)))


def teste_paridade(quantos=200):
    node = shutil.which("node")
    if not node:
        print("5. Script × HTML: pulado, sem Node")
        return
    print(f"5. Script × JavaScript do painel: {quantos} combinações sorteadas")
    rng, casos, esperado = random.Random(7), [{"tipo": "tabelas"}], [None]

    def caso(c, e):
        casos.append(c)
        esperado.append(e)
    for i in range(quantos):
        mapa = mapa_aleatorio(rng)
        d = P.vazio("Sorteio")
        caso({"tipo": "importar", "dados": copy.deepcopy(d), "mapa": mapa}, None)
        P.importar_mapa(d, {"mapa": mapa})
        esperado[-1] = {"dados": copy.deepcopy(d)}
        inicial = i % 2 == 0
        if not inicial:
            d = copy.deepcopy(EX["painel"])
            mapa = mapa_aleatorio(rng)
            fora = P.dores_fora(d, mapa)
            caso({"tipo": "importar", "dados": copy.deepcopy(d), "mapa": mapa}, None)
            P.importar_mapa(d, {"mapa": mapa})
            esperado[-1] = {"dados": copy.deepcopy(d), "fora": len(fora) + len(P.aceites_do_mapa(mapa)[1])}
        b = blocos_aleatorios(rng, d)
        n, e, m, a = P.aplicar(d, b, inicial)
        caso({"tipo": "aplicar", "dados": copy.deepcopy(d), "bloco": b, "inicial": inicial}, {"dados": n, "erros": e, "mudou": m, "avisos": a})
        abas, totais = P.conferir(n)
        caso({"tipo": "conferir", "dados": n}, {"abas": abas, "totais": totais})
        caso({"tipo": "prompt", "dados": n}, P.gerar_prompt(n))
    with tempfile.TemporaryDirectory() as t:
        arq = pathlib.Path(t) / "casos.json"
        arq.write_text(json.dumps(casos, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([node, str(AQUI / "ponte.js"), str(SKILL / "assets/painel.html"), str(arq)], capture_output=True, text=True, timeout=300)
    ok(r.returncode == 0, "o motor do painel roda no Node", r.stderr)
    if r.returncode:
        return
    saida = json.loads(r.stdout)
    T = saida[0]
    ok(T["campos"] == P.CAMPOS and {k: tuple(v) for k, v in T["valores"].items()} == P.VALORES and T["meta"] == P.META and
       tuple(T["listas"]) == P.LISTAS and T["apelidos"] == P.APELIDOS and T["sinonimos"] == P.SINONIMOS, "tabelas de campos e valores iguais")
    for c, e, o in list(zip(casos, esperado, saida))[1:]:
        if c["tipo"] == "importar":
            ok(igual(o["dados"], e["dados"]), "importar igual", difere(e["dados"], o["dados"]))
            if "fora" in e:
                ok(len(o["avisos"]) == e["fora"], "avisos do mapa novo iguais", o["avisos"])
        else:
            ok(igual(o, e), f"{c['tipo']} igual", (c.get("bloco"), difere(e, o)))


def difere(a, b, onde=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return next((x for k in {**a, **b} if (x := difere(a.get(k), b.get(k), f"{onde}.{k}"))), "")
    if isinstance(a, (list, tuple)) and isinstance(b, list) and len(a) == len(b):
        return next((x for i, (p, q) in enumerate(zip(a, b)) if (x := difere(p, q, f"{onde}[{i}]"))), "")
    return "" if a == b else f"{onde}: script {str(a)[:300]!r} · painel {str(b)[:300]!r}"


def teste_pacote():
    print("6. Pacote e limites")
    L = modulo("limites", FERRAMENTAS / "conferir_limites.py")
    _, erros = L.conferir([AGENTE.name])
    ok(not erros, "limites do Agent Builder", erros)
    T = modulo("montar", FERRAMENTAS / "montar_skills.py")
    ok(not [x for x in T.montar(conferir=True) if AGENTE.name in x.parts], "script da skill em dia com codigo/")
    d = json.loads((AGENTE / "pacote/declarativeAgent_0.json").read_text(encoding="utf-8"))
    instr, md = d["instructions"], (SKILL / "SKILL.md").read_text(encoding="utf-8")
    ok(comando() in instr, "o comando das instruções é o mesmo da skill")
    ok("modelo GPT" in instr, "as instruções dizem qual modelo escolher")
    for a in P.ACOES:
        ok(f'"acao":"{a}"' in md, f"ação {a} documentada na skill")
    for classe, campos in P.CAMPOS.items():
        linha = next((x for x in md.splitlines() if x.startswith("| `" + ("R0`" if classe == "R" else classe + "-01`"))), "")
        faltam = [c for c in campos if c not in P.COMUNS and not re.search(rf"\b{c}\b", linha)]
        ok(linha and not faltam, f"campos de {classe} documentados", faltam)
    G = modulo("gerar", AGENTE / "codigo/gerar_pacote.py")
    ok(all((AGENTE / "pacote" / n).read_text(encoding="utf-8") == G.texto(x) for n, x in G.montar().items()), "pacote em dia com instrucoes.md")
    Z = modulo("empacotar", FERRAMENTAS / "empacotar_skills.py")
    ok(all(z.exists() and z.read_bytes() == Z.zip_da_pasta(p) for p, z in Z.alvos() if AGENTE in p.parents), "skills-zip em dia")
    ok((AGENTE / "exemplo.html").read_text(encoding="utf-8") == P.embutir(P.achar_asset(P.MODELO), EX["painel"], EX["prototipo"]), "exemplo.html em dia")
    F = modulo("fixtures", AQUI / "gerar_fixtures.py")
    ok((AGENTE / "painel-em-branco.html").read_text(encoding="utf-8") == F.em_branco(), "painel-em-branco.html em dia")
    ok({s["folder"].split("/")[1] for s in d["agent_skills"]} == {p.name for p in SKILLS.iterdir()}, "todas as skills no manifesto")
    n, e, m, a = P.aplicar(EX["painel"], {})
    ok(igual(n, EX["painel"]) and not e and not a, "o exemplo está íntegro", a)


if __name__ == "__main__":
    for t in (teste_comandos, teste_prototipo, teste_mapeador, teste_regras, teste_paridade, teste_pacote):
        t()
    print(f"\n{N - len(FALHAS)} de {N} conferências passaram.")
    sys.exit(1 if FALHAS else 0)
