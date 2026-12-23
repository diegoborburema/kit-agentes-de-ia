"""Confere o Mapeador AS IS sem o Copilot: o script da mapa-codigo, o HTML e os limites do pacote.

Uso, na raiz do repositório:  python produto/mapeador-as-is/testes/conferir_codigo.py
Precisa do bash; com o Node instalado, compara também o script com o JavaScript do HTML (as regras existem nos dois).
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
SKILL = AGENTE / "pacote/skills/mapa-codigo"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("mapa_as_is", SKILL / "scripts/mapa_as_is.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
EX = json.loads((SKILL / "assets/exemplo-mapa.json").read_text(encoding="utf-8"))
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
    """Uma conversa: pasta de trabalho vazia e as skills numa pasta com outro nome, como no Agent Builder."""

    def __init__(self):
        self.raiz = pathlib.Path(tempfile.mkdtemp())
        self.dados = self.raiz / "dados"
        self.dados.mkdir()
        shutil.copytree(SKILL, self.raiz / "skills/x1-mapa-codigo")
        self.cmd = comando().replace("find / ", f"find {self.raiz} ").replace("python ", f"{sys.executable} ", 1)

    def rodar(self, pedido, cru=False):
        txt = pedido if cru else "'" + json.dumps(pedido, ensure_ascii=False).replace("'", "\\u0027") + "'"
        r = subprocess.run(["bash", "-c", f"{self.cmd} {txt}"], capture_output=True, text=True,
                           env=dict(os.environ, MAPA_PASTA=str(self.dados)), timeout=60)
        return r.stdout + r.stderr

    def mapa(self, saida):
        return M.ler_arquivo(re.search(r"^GRAVADO: (.+?\.html)", saida, re.M)[1])

    def por(self, nome, mapa, estado=None):
        html = (SKILL / "assets/mapa-as-is.html").read_text(encoding="utf-8")
        (self.dados / nome).write_text(M.embutir(html, mapa, estado or {}), encoding="utf-8")


def bl(**k):
    return dict({"mapa_asis": "atualizacao", "projeto": "Reembolso"}, **k)


B1 = bl(resumo="abertura", set={"contexto": {"descricao": "Custa R$ 5 `crase` $(date) 100% \"aspas\" d’água\nlinha 2 </script>", "escopo_dentro": ["A", "B", "C"]}},
        upsert={"personas": [{"id": "cap", "nome": "Analista CAP"}], "pessoas": [{"id": "p_ana", "nome": "Ana", "persona": "cap"}],
                "fluxos": [{"id": "sol", "nome": "1 · Solicitação", "raias": ["cap"]}],
                "etapas": [{"id": "S1", "fluxo": "sol", "titulo": "Confere", "raia": "cap", "dores": ["D1", {"texto": "D2", "impacto": "alto"}, "D3"],
                            "tarefas": [{"acao": a} for a in ("abrir", "comparar", "devolver", "aprovar")]},
                           {"id": "S2", "fluxo": "sol", "titulo": "Paga", "raia": "cap"}],
                "perguntas": [{"id": "q", "titulo": "Abertura", "quem": "cap", "itens": ["Qual o volume? " + "detalhe " * 30, {"texto": "Existe SLA?", "bloqueia": True}]}]})


def teste_comandos():
    print("1. Comandos, pelo bash")
    s = Sala()
    t = s.rodar({"acao": "ler"})
    ok("ERRO" in t and "novo" in t, "ler sem mapa orienta", t)
    t = s.rodar({"acao": "novo", "projeto": "Reembolso", "bloco": B1})
    ok("GRAVADO" in t and "Mapa AS IS Reembolso v1 r01.html" in t, "novo grava", t)
    d = s.mapa(t)["mapa"]
    ok(d["contexto"]["descricao"] == B1["set"]["contexto"]["descricao"], "texto especial chega inteiro", d["contexto"])
    ok("já existe" in s.rodar({"acao": "novo", "projeto": "Reembolso", "bloco": B1}), "novo não passa por cima")
    t = s.rodar({"acao": "atualizar", "bloco": bl(upsert={"etapas": [{"id": "S1", "tarefas": [{"acao": "nova"}], "dores": ["D4"]}]}, set={"contexto": {"escopo_dentro": ["D"]}})})
    ok("NÃO GRAVADO" in t and "S1.tarefas" in t and "4 de 4" in t and "S1.dores" in t and "contexto.escopo_dentro" in t, "lista que apagaria itens é recusada", t)
    t = s.rodar({"acao": "atualizar", "bloco": bl(listas={"etapas": [{"id": "S1", "tarefas": [{"acao": "nova", "apos": "0"}, {"id": "1", "como": "ERP"}, {"id": "3", "novo": "aprovar no app"}], "dores": ["D4", {"texto": "D3", "remover": True}]}], "contexto": {"escopo_dentro": ["D"]}})})
    d = s.mapa(t)["mapa"]
    e = d["fluxos"][0]["etapas"][0]
    ok([x["acao"] for x in e["tarefas"]] == ["abrir", "nova", "comparar", "devolver", "aprovar no app"], "listas acrescenta sem apagar", e)
    ok([x["id"] for x in e["tarefas"]] == ["0", "4", "1", "2", "3"] and e["tarefas"][2]["como"] == "ERP", "ids das tarefas não mudam", e)
    ok(e["dores"] == ["D1", {"texto": "D2", "impacto": "alto"}, "D4"] and d["contexto"]["escopo_dentro"] == ["A", "B", "C", "D"], "dores e escopo", e)
    ok("r02" in t, "revisão nova", t)
    t = s.rodar({"acao": "atualizar", "bloco": bl(upsert={"etapas": [{"id": "S1", "dores": ["D1"]}]}, substituir=["S1.dores"])})
    ok("GRAVADO" in t and s.mapa(t)["mapa"]["fluxos"][0]["etapas"][0]["dores"] == ["D1"], "substituir declarado troca a lista", t)
    trunc = M.curto(B1["upsert"]["perguntas"][0]["itens"][0].strip(), 170)
    t = s.rodar({"acao": "atualizar", "bloco": bl(upsert={"perguntas": [{"id": "q", "itens": [{"texto": trunc, "resposta": "1200"}, {"id": "1", "resposta": "Não"}]}]})})
    q = s.mapa(t)["mapa"]["perguntas"][0]["itens"]
    ok(len(q) == 2 and q[0]["resposta"] == "1200" and not q[0]["texto"].endswith("…") and q[1]["resposta"] == "Não" and q[1]["texto"] == "Existe SLA?", "pergunta cortada ou por id não duplica", q)
    ok("NADA MUDOU" in s.rodar({"acao": "atualizar", "bloco": bl(upsert={"etapas": [{"id": "S2", "titulo": "Paga"}]})}), "bloco repetido não gera arquivo")
    n = len(list(s.dados.iterdir()))
    ok("CONFERIDO" in s.rodar({"acao": "atualizar", "so_conferir": True, "bloco": bl(upsert={"etapas": [{"id": "S2", "titulo": "Paga já"}]})}) and len(list(s.dados.iterdir())) == n, "só conferir não grava")
    t = s.rodar({"acao": "desfazer"})
    ok("GRAVADO" in t and "resposta" not in s.mapa(t)["mapa"]["perguntas"][0]["itens"][0], "desfazer volta uma gravação", t)
    t = s.rodar({"acao": "ver", "itens": ["S1", "q", "pauta", "xx"]})
    ok('"id": "4"' in t and "'xx' não existe" in t and "BLOQUEIA" in t and "[q#1]" in t, "ver mostra ids e textos", t)
    ok("PEDIDO INVÁLIDO" in s.rodar('{"acao": "ler"}', cru=True), "pedido sem aspas simples")
    ok("PEDIDO INVÁLIDO" in s.rodar("'{\"acao\": \"ler\",'", cru=True), "JSON quebrado")
    ok("PEDIDO INVÁLIDO" in s.rodar({"acao": "xis"}), "ação desconhecida")
    ok("outro" not in s.rodar({"acao": "atualizar", "bloco": dict(bl(), projeto="Outro")}).lower() or "ERRO" in s.rodar({"acao": "atualizar", "bloco": dict(bl(upsert={"kpis": [{"rotulo": "a", "valor": "1"}]}), projeto="Outro")}), "bloco de outro projeto")
    ok("mais de um" not in (s.rodar({"acao": "exemplo"}) + s.rodar({"acao": "ler"})), "exemplo não confunde a escolha do mapa")
    ok("GRAVADO" in s.rodar({"acao": "json"}), "json")
    t = subprocess.run(["bash", "-c", comando().replace("find / ", "find /home/nada ").replace("python ", f"{sys.executable} ", 1) + " '{}'"], capture_output=True, text=True)
    ok("can't find '__main__'" in t.stderr or "can't open file" in t.stderr, "script ausente dá o erro descrito no SKILL.md", t.stderr)
    grande = bl(upsert={"etapas": [{"id": f"G{i}", "fluxo": "sol", "titulo": f"Atividade {i}", "raia": "cap", "descricao": "x" * 900} for i in range(80)]})
    t = s.rodar({"acao": "atualizar", "bloco": grande})
    ok("GRAVADO" in t, "bloco de 80 mil caracteres", t)
    partes = [s.rodar({"acao": "ler", "parte": i}) for i in (1, 2)]
    ok("[parte 1 de" in partes[0] and max(map(len, partes)) < 8000, "saída longa sai em partes", [len(x) for x in partes])


def voto(s, a, t=1):
    return {"s": s, "a": a, "t": t}


def teste_validacao():
    print("2. Validações do time")
    s = Sala()
    base = s.mapa(s.rodar({"acao": "novo", "projeto": "Reembolso", "bloco": B1}))["mapa"]
    s.por("ana.html", base, {"projeto": "Reembolso", "versao": 1, "autor": "Ana", "v": {"step_S1": voto("ok", "Ana"), "tk_S1_1": voto("nao", "Ana"), "step_S2": voto("ok", "Ana")},
                             "n": {"resp_q_1": "Sim, 10 dias"}, "q": {"q_1": True}, "s": [{"id": "a", "tipo": "Ferramenta", "texto": "Falta o portal", "a": "Ana"}]})
    s.por("bia.html", base, {"projeto": "Reembolso", "versao": 1, "autor": "Bia", "v": {"step_S1": voto("nao", "Bia", 5), "step_S2": voto("ok", "Bia")},
                             "n": {"step_S1": "não fazemos", "resp_q_1": "Não existe"}, "q": {"q_1": True}})
    s.por("velho.html", dict(base, meta=dict(base["meta"], versao=0)), {"projeto": "Reembolso", "versao": 0, "autor": "Caio", "v": {"step_S1": voto("nao", "Caio")}})
    outro = copy.deepcopy(base)
    outro["meta"]["projeto"] = "Outro"
    s.por("outro.html", outro, {"projeto": "Outro", "versao": 1, "autor": "Zé", "v": {"step_S1": voto("nao", "Zé")}})
    # um bloco no meio da validação muda a lista de tarefas: o voto tem de seguir a tarefa
    t = s.rodar({"acao": "atualizar", "projeto": "Reembolso", "bloco": bl(listas={"etapas": [{"id": "S1", "tarefas": [{"acao": "nova", "antes": "inicio"}]}]})})
    ok("GRAVADO" in t, "atualiza com cópias na conversa", t)
    t = s.rodar({"acao": "validacoes", "projeto": "Reembolso"})
    ok("CONFLITOS (2)" in t and "Ana: ✓" in t and "Bia: ✕" in t and "PRÉVIA" in t and "velho.html" in t and "outro.html" in t, "prévia lista conflitos e o que ficou de fora", t)
    antes = set(s.dados.iterdir())
    t = s.rodar({"acao": "incorporar", "projeto": "Reembolso"})
    r = s.mapa(t)
    d = r["mapa"]
    e = d["fluxos"][0]["etapas"]
    ok(d["meta"]["versao"] == 2 and "v2 r01" in t and r["bruto"].get("limpo") and not M.tem_dados(r["estado"]), "versão nova, sem notas velhas", t)
    ok([x["acao"] for x in e[0]["tarefas"]] == ["nova", "abrir", "devolver", "aprovar"], "retira a tarefa votada, não a da posição", e[0]["tarefas"])
    ok(e[0]["status"] == "val" and e[1]["status"] == "ok" and len(e) == 2, "conflito fica a verificar; consenso confirma", e)
    ok("resposta" not in d["perguntas"][0]["itens"][1] and sum("CONFLITO" in x for x in d["validacao"]["revisar"]) == 2, "respostas diferentes não são gravadas", d["validacao"])
    ok("Falta o portal" in t and "## Para revisar" in s.rodar({"acao": "ler", "projeto": "Reembolso"}), "sugestões e revisão seguem no mapa", t)
    ok("Nenhuma validação" in s.rodar({"acao": "validacoes", "projeto": "Reembolso"}), "não incorpora duas vezes")
    t = s.rodar({"acao": "desfazer", "projeto": "Reembolso"})
    ok("GRAVADO" in t and s.mapa(t)["mapa"]["meta"]["versao"] == 1, "desfazer a incorporação volta à v1", t)
    t = s.rodar({"acao": "incorporar", "projeto": "Reembolso", "decisoes": [{"item": "S1", "decisao": "nao"}, {"item": "q#1", "resposta": "10 dias"}]})
    d = s.mapa(t)["mapa"]
    ok("CONFLITOS" not in t and [x["id"] for x in d["fluxos"][0]["etapas"]] == ["S2"] and d["fluxos"][0]["removidos"][0]["id"] == "S1", "decisão do time vale", t)
    ok(d["perguntas"][0]["itens"][1]["resposta"] == "10 dias", "resposta decidida entra", d["perguntas"])
    ok("não existe no mapa" in s.rodar({"acao": "validacoes", "arquivo": "ana.html", "decisoes": [{"item": "ZZ", "decisao": "ok"}]}), "decisão sobre item inexistente")
    ok(antes <= set(s.dados.iterdir()) | {p for p in antes}, "arquivos do usuário ficam como estavam")


def teste_duas_pastas():
    print("3. Anexos numa pasta e gravação em outra, como no Claude")
    s = Sala()
    base = s.mapa(s.rodar({"acao": "novo", "projeto": "Reembolso", "bloco": B1}))["mapa"]
    anexos = s.raiz / "anexos"
    anexos.mkdir()
    for f in s.dados.iterdir():
        f.unlink()
    s.por("mapa.html", base, {"projeto": "Reembolso", "versao": 1, "autor": "Ana", "v": {"step_S1": voto("ok", "Ana")}})
    shutil.move(s.dados / "mapa.html", anexos / "mapa.html")
    anexos.chmod(0o555)
    os.environ["MAPA_ANEXOS"] = str(anexos)
    try:
        ok("MAPA: Reembolso" in s.rodar({"acao": "ler"}), "lê o anexo")
        t = s.rodar({"acao": "incorporar"})
        ok("GRAVADO" in t and str(s.dados) in t and [p.name for p in anexos.iterdir()] == ["mapa.html"], "grava na outra pasta e não mexe no anexo", t)
        t = s.rodar({"acao": "atualizar", "bloco": bl(upsert={"kpis": [{"rotulo": "a", "valor": "1"}]})})
        ok("v2 r02" in t, "segue da versão gravada, não do anexo", t)
        ok("PRÉVIA" in s.rodar({"acao": "validacoes", "arquivo": "mapa.html"}), "acha o anexo pelo nome")
    finally:
        del os.environ["MAPA_ANEXOS"]
        anexos.chmod(0o755)


def teste_posicao():
    print("4. Posição no fluxo desenhado")
    d, R = M.simular(EX, {"projeto": EX["meta"]["projeto"], "upsert": {"etapas": [{"id": "S1b", "fluxo": "sol", "apos": "S1", "titulo": "Nova", "raia": "sac"}]}})
    et = d["fluxos"][0]["etapas"]
    ok(len({(x["raia"], x["col"]) for x in et}) == len(et) and not R.erros, "atividade inserida não cobre outra", [(x["id"], x["col"]) for x in et])
    d2, _ = M.simular(d, {"remover": {"etapas": ["S1b"]}})
    ok([x["col"] for x in d2["fluxos"][0]["etapas"]] == [x["col"] for x in M.normalizar_ids(copy.deepcopy(EX))["fluxos"][0]["etapas"]], "tirar fecha a coluna")


def mapa_pronto():
    """Um mapa que cumpre todos os critérios, menos o aceite."""
    et = [{"id": f"P{i}", "titulo": f"Passo {i}", "raia": "cap", "status": "ok" if i < 3 else "doc", "descricao": "d", "frequencia": "Diário", "sistemas": ["erp"],
           "entradas": ["e"], "tarefas": [{"acao": "a"}, {"acao": "b"}]} for i in range(4)]
    et[0].update(critica="sim", critica_quem="Marcos", dores=[{"texto": "Atrasa", "impacto": "alto", "causa": "Fila única"}],
                 medidas={"execucao": {"valor": "10 min", "base": "estimado"}, "espera": {"base": "não sabemos"}, "volume": {"valor": 1200, "base": "medido", "fonte": "ERP, nov/26"}})
    d = M.novo_mapa("Pronto")
    d.update(contexto={"descricao": "d", "problema": "p", "objetivos": ["o"], "escopo_dentro": ["e"], "metricas": [{"indicador": "i"}]},
             personas=[{"id": "cap", "nome": "CAP"}], sistemas=[{"id": "erp", "nome": "ERP", "descricao": "d", "dono": "TI", "atualizacao": "diária"}],
             regras=[{"id": "R1", "titulo": "Alçada", "descricao": "d", "dono": "CAP", "status": "ok", "etapas": ["P0"]}],
             macro=[{"id": f"m{i}", "titulo": "m"} for i in range(3)], fluxos=[{"id": "f", "nome": "F", "raias": ["cap"], "etapas": et}],
             perguntas=[{"id": "q", "titulo": "Q", "itens": [{"texto": "Existe SLA?", "bloqueia": True, "resposta": "Não"}]}])
    return M.normalizar_ids(d)


def abertos(d):
    P = M.calcular_pendencias(d)
    return [c["id"] for c in P["prontidao"]["criterios"] if not c["ok"]], P["etapa"]


def teste_prontidao():
    print("5. Prontidão e aceite")
    d = mapa_pronto()
    ok(abertos(d) == (["aceite"], "validacao"), "completo, sem aceite: pronto, ainda em validação", abertos(d))
    ok(M.calcular_pendencias(d)["prontidao"]["pronto"], "atividade não crítica sem validação não segura o marco")

    def com(**k):
        x = copy.deepcopy(d)
        x["fluxos"][0]["etapas"][0].update(k)
        return abertos(x)[0]
    med = d["fluxos"][0]["etapas"][0]["medidas"]
    ok(com(critica_quem=None) == ["criticas", "aceite"], "crítica sem o nome de quem confirmou é só sugestão", com(critica_quem=None))
    ok(com(critica="nao") == ["criticas", "validadas", "medidas", "dores", "regras", "dados", "aceite"], "sem atividade crítica não há prontidão", com(critica="nao"))
    ok(com(status="val") == ["validadas", "aceite"], "crítica não validada")
    ok(com(medidas=dict(med, espera={})) == ["medidas", "aceite"], "medida que falta")
    ok(com(medidas=dict(med, volume={"valor": "9", "base": "medido"})) == ["medidas", "aceite"], "medido sem fonte não vale")
    ok(com(medidas=None, esforco="10 min", volume="9") == ["medidas", "aceite"], "texto antigo pede a base")
    ok(com(dores=[{"texto": "x", "impacto": "alto"}]) == ["dores", "aceite"], "dor alta sem causa")
    x = copy.deepcopy(d)
    x["fluxos"][0]["etapas"][1]["dores"] = [{"texto": "x", "impacto": "alto"}]
    ok("criticas" in abertos(x)[0], "dor de impacto alto sugere atividade crítica")
    x = copy.deepcopy(d)
    x["perguntas"][0]["itens"][0].pop("resposta")
    x["validacao"] = {"revisar": ["CONFLITO · Atividade [P0] Passo 0 — votos", "CONFLITO · Atividade [P3] Passo 3 — votos", "CONFLITO · Persona [cap] CAP — votos"]}
    x["fluxos"][0]["etapas"][3]["status"] = "val"
    x["meta"]["etapa"] = "validado"
    ok(abertos(x) == (["perguntas", "conflitos", "aceite"], "validacao"), "bloqueio, conflito e etapa escrita à mão", abertos(x))
    c = next(c for c in M.calcular_pendencias(x)["prontidao"]["criterios"] if c["id"] == "conflitos")["faltam"]
    ok(len(c) == 2 and "P0" not in str(c), "conflito resolvido no mapa deixa de contar", c)
    vazio = copy.deepcopy(d)
    vazio.update(contexto={}, regras=[])
    for s in vazio["fluxos"][0]["etapas"]:
        for k in ("critica", "medidas", "dores"):
            s.pop(k, None)
        s["status"] = "ok"
    ok(abertos(vazio)[1] == "entrevistas", "tudo ok com o resto vazio não vira validado", abertos(vazio))

    s = Sala()
    s.por("Mapa.html", d)
    t = s.rodar({"acao": "ler"})
    ok("PRONTO PARA O ACEITE" in t and "· CRÍTICA" in t, "ler mostra a prontidão", t)
    ok("falta \"quem\"" in s.rodar({"acao": "aceite"}), "aceite sem nome é recusado")
    ok("NÃO GRAVADO" in s.rodar({"acao": "atualizar", "bloco": bl(projeto="Pronto", set={"aceites": [{"quem": "Eu"}]})}), "aceite não entra por outro campo")
    t = s.rodar({"acao": "aceite", "quem": "Marcos", "papel": "Gerente de CAP", "data": "2026-12-23"})
    m = s.mapa(t)["mapa"]
    ok(m["aceites"] == [{"quem": "Marcos", "data": "2026-12-23", "versao": 1, "papel": "Gerente de CAP"}] and abertos(m) == ([], "validado"), "aceite registrado", m.get("aceites"))
    ok("NADA MUDOU" not in t and "aceito por Marcos" in s.rodar({"acao": "ver", "itens": ["prontidao"]}), "ver prontidao")
    t = s.rodar({"acao": "atualizar", "bloco": bl(projeto="Pronto", upsert={"kpis": [{"rotulo": "a", "valor": "1"}]})})
    ok(abertos(s.mapa(t)["mapa"])[1] == "validado", "mudança fora do processo não derruba o aceite")
    t = s.rodar({"acao": "atualizar", "bloco": bl(projeto="Pronto", upsert={"etapas": [{"id": "P1", "dores": [{"texto": "Nova", "impacto": "alto"}]}]})})
    m = s.mapa(t)["mapa"]
    ok(abertos(m) == (["criticas", "medidas", "dores", "aceite"], "validacao") and "depois do aceite de Marcos" in t, "mudou o processo: o aceite cai", abertos(m))
    t = s.rodar({"acao": "aceite", "quem": "Marcos"})
    ok("NÃO GRAVADO" in t and "ressalvas" in t, "critério em aberto pede ressalvas", t)
    t = s.rodar({"acao": "aceite", "quem": "Marcos", "ressalvas": "A dor nova fica para a próxima onda"})
    m = s.mapa(t)["mapa"]
    ok(len(m["aceites"]) == 2 and len(m["aceites"][-1]["em_aberto"]) == 3 and abertos(m)[1] == "validado", "aceite com ressalvas guarda o que ficou em aberto", m["aceites"])
    t = s.rodar({"acao": "aceite", "quem": "marcos", "retirar": True})
    ok(abertos(s.mapa(t)["mapa"])[1] == "validacao", "retirar o aceite", t)


def teste_visao():
    print("Visão geral para quem é de fora")
    ex = copy.deepcopy(EX)
    ok(M.avisos_visao(ex) == [], "o mapa de exemplo segue a própria regra", M.avisos_visao(ex))
    ok([k["valor"] for k in M.destaques(ex)] == [k["valor"] for k in ex["kpis"][:4]], "4 números no topo; o marcado como false fica na tabela")
    d = mapa_pronto()
    d["meta"]["resumo"] = "r"
    d["kpis"] = [{"rotulo": f"n{i}", "valor": f"{i} mil"} for i in range(6)] + [{"rotulo": "Base", "valor": "312.400 (slide de volumes)"}, {"rotulo": "principal", "valor": "9%", "destaque": True}]
    ok([k["rotulo"] for k in M.destaques(d)] == ["principal", "n0", "n1", "n2"], "no máximo 4, o destaque primeiro", M.destaques(d))
    ok(len(M.avisos_visao(d)) == 1 and "Base" in M.avisos_visao(d)[0], "número com a fonte dentro do valor é apontado", M.avisos_visao(d))
    d["kpis"] = []
    for campo, txt, parte in (("descricao", "Bloqueio no ERP pelo time de XPTO", "ERP, XPTO"), ("objetivos", ["Entender o processo atual"], "objetivo do mapeamento"), ("problema", "x" * 400, "texto longo")):
        x = copy.deepcopy(d)
        x["contexto"][campo] = txt
        ok(len(M.avisos_visao(x)) == 1 and parte in M.avisos_visao(x)[0], f"aponta {parte}", M.avisos_visao(x))
    s = Sala()
    d["contexto"]["problema"] = "Fila no ERP"
    s.por("Mapa.html", d)
    ok("Visão geral a reescrever" in s.rodar({"acao": "ler"}), "ler propõe reescrever um mapa antigo")
    t = s.rodar({"acao": "atualizar", "bloco": bl(projeto="Pronto", upsert={"kpis": [{"rotulo": "a", "valor": "1"}]})})
    ok("GRAVADO" in t and "siglas" in t, "o aviso não impede a gravação", t)


def ordena(x):
    if isinstance(x, dict):
        return {k: ordena(v) for k, v in sorted(x.items()) if k not in ("_rev", "data", "t")}
    return [ordena(v) for v in x] if isinstance(x, list) else x


def blocos_aleatorios(rng):
    et = [s["id"] for f in EX["fluxos"] for s in f["etapas"]]
    e = {"id": rng.choice(et)}
    alvo = next(s for f in EX["fluxos"] for s in f["etapas"] if s["id"] == e["id"])
    tf = [{"id": str(rng.randint(0, 4)), "como": "novo jeito"}, {"acao": "Tarefa nova", "apos": rng.choice(["0", "inicio", "9"])}, {"id": "0", "remover": True}, {"id": "1", "novo": "Texto novo"}, {"acao": "Outra", "saida": None}]
    ops = [
        {"listas": {"etapas": [dict(e, tarefas=rng.sample(tf, 3), dores=["Dor nova", {"texto": "x", "remover": True}], sistemas=["erp"])]}},
        {"upsert": {"etapas": [dict(e, tarefas=[{"acao": "só esta"}], descricao="d", volume=None)]}, "substituir": [e["id"] + ".tarefas"] if rng.random() < .5 else []},
        {"upsert": {"etapas": [dict(e, apos=rng.choice(et + ["inicio", "nada"]), status="val")]}},
        {"upsert": {"etapas": [dict(e, fluxo=rng.choice(["sol", "rec", "fin", "xx"]))]}},
        {"upsert": {"etapas": [{"id": "N1", "fluxo": "rec", "titulo": "N", "raia": rng.choice(["log", "Nova raia", ""]), rng.choice(["apos", "antes"]): rng.choice(et), "tarefas": ["a", {"acao": "b", "id": "7"}]}]}},
        {"remover": {"etapas": [{"id": e["id"], "motivo": "m"}, "zz"], "glossario": ["cfop"], "personas": ["kam"], "perguntas": [{"grupo": "q_sol", "id": "1"}, "q_fin"]}},
        {"upsert": {"kpis": [{"rotulo": rng.choice(["clientes", "Limite de XPTO", "x" * 61]), "valor": rng.choice(["312 mil", "312.400 (slide de volumes)", "muitos", 7, "1234567890123456"]), "destaque": rng.choice([True, False, None])}]}},
        {"set": {"contexto": {"objetivos": [rng.choice(["Entender o AS IS (CRM) com o SAP e o ERP", "Levantar volumes", "Reduzir a perda", {"texto": "Fechar o TO BE"}])], "descricao": rng.choice(["A área de PMO (PMO) e a TI", "x" * 381, None, "ÁREA e2e NF-e O2C"])},
                 "meta": {"resumo": rng.choice([None, "r", "Ver **KAM**"])}}, "substituir": ["contexto.objetivos"]},
        {"set": {"contexto": {"objetivos": ["Reduzir o lead time solicitação → crédito de 24 para até 10 dias"], "problema": None, "objetivo_destaque": {"texto": "t"}}, "meta": {"etapa": "validado"}, "realimentacao": "r"}},
        {"listas": {"contexto": {"escopo_fora": ["Novo", {"texto": "Novo", "novo": "Novíssimo"}], "metricas": [{"indicador": "Ligações de status por devolução", "meta": "0"}]}, "personas": [{"id": "sac", "dores": ["Mais uma"], "nome": ["x"]}], "regras": [{"id": "nao", "etapas": ["S1"]}]}},
        {"upsert": {"perguntas": [{"id": "q_log", "itens": [{"texto": "O critério de destino muda por categoria?", "resposta": "Sim"}, "Nova?", {"id": "0", "quem": "sac"}, {"id": "9"}]}, {"id": "qn", "titulo": "N", "itens": ["a", "b"]}],
                    "personas": [{"id": "sac", "dores": None}, {"id": "p_ana", "nome": "Repetido"}], "kpis": [{"rotulo": "Taxa de devolução sobre o faturamento", "valor": "3%"}, {"valor": "1"}], "glossario": [["Novo", "def"]],
                    "sessoes": [{"data": "2027-01-05", "titulo": "E", "planejada": True, "participantes": ["Ana"]}], "xyz": []}, "campo": 1},
        {"upsert": {"etapas": [dict(e, critica=rng.choice(["sim", "nao", "sugerida", True, "talvez", None]), critica_quem=rng.choice(["Fernanda", None]),
                                    medidas=rng.choice([{"espera": {"valor": "2 dias", "base": "medido", "fonte": rng.choice(["ERP", None])}}, {"volume": {"base": "Não sabemos"}, "execucao": {"valor": 0, "base": "estimada"}},
                                                        {"espera": "1 dia"}, {"volume": {"valor": "9", "base": "chute"}}, {"custo": {"valor": "9"}}, None]))]},
         "listas": {"etapas": [dict(e, dores=[{"texto": "Dor alta", "impacto": "alto", "causa": rng.choice(["c", None])}])]}},
        {"aceite": rng.choice([{"quem": "Fernanda", "ressalvas": "r"}, {"quem": "Fernanda"}, {"quem": ""}, {"quem": "Zé", "retirar": True}])},
        {"aceite": {"quem": "Elisa", "ressalvas": "r", "data": "2026-12-01"}},
        {"set": {"validacao": {"revisar": ["CONFLITO · Tarefa [S3#1] t — votos", "CONFLITO · Regra [RN03] r — votos", "CONFLITO · Regra [RN01] r — votos", "CONFLITO · Pergunta [q_sol#2] p — votos", "outra coisa"]}}},
        {"upsert": {"fluxos": [{"id": "novo", "nome": "Novo", "raias": ["sac"], "etapas": [{"id": "X1", "titulo": "X", "raia": "sac", "col": 0}, {"id": "X2", "titulo": "Y", "raia": "sac", "antes": "X1"}]}, {"id": "sol", "raias": ["sac"]}]}},
    ]
    return [dict(copy.deepcopy(o), mapa_asis="atualizacao", projeto=EX["meta"]["projeto"]) for o in rng.sample(ops, rng.randint(1, 4))]


def estado_aleatorio(rng, autor, d):
    ks = [k for k in M.catalogo(d) if not k.startswith(("resp_", "ctx_", "q_"))]
    rs = [k for k in M.catalogo(d) if k.startswith("resp_")]
    o = {"projeto": d["meta"]["projeto"], "versao": 2, "autor": autor, "v": {}, "n": {}, "q": {}, "s": [], "t": rng.randint(1, 99)}
    for k in rng.sample(ks, 14):
        o["v"][k] = voto(rng.choice(["ok", "ok", "ajustar", "nao", "naosei"]), autor + rng.choice(["", " (sessão com Ana)"]), rng.randint(1, 99))
        if rng.random() < .5:
            o["n"][k] = "nota de " + autor
    for k in rng.sample(ks, 3):
        o["n"][k] = "comentário " + autor
    for k in rng.sample(rs, 4):
        o["n"][k] = rng.choice(["igual", "resposta " + autor])
        if rng.random() < .7:
            o["q"][k[5:]] = True
    if rng.random() < .5:
        o["s"].append({"id": autor, "tipo": "Regra", "texto": "Sugestão " + autor, "fluxo": "sol", "a": autor})
    return o


def teste_paridade(n=120):
    print("6. Script × JavaScript do HTML")
    if not shutil.which("node"):
        print("  (sem Node: comparação pulada)")
        return
    rng, casos, meus = random.Random(7), [], []
    base = M.normalizar_ids(copy.deepcopy(EX))
    for i in range(n):
        bs = blocos_aleatorios(rng)
        casos.append({"tipo": "blocos", "mapa": EX, "blocos": bs})
        d, E, A = copy.deepcopy(base), [], []
        for b in bs:
            R = M.Resultado()
            d = M.aplicar_bloco(d, b, R)
            E, A = E + R.erros, A + R.avisos
        R = M.Resultado()
        M.validar_mapa(d, R)
        meus.append({"d": d, "erros": E + R.erros, "avisos": A + R.avisos})
        P = M.calcular_pendencias(d) if not R.erros else None
        if P:
            casos.append({"tipo": "pend", "mapa": d})
            meus.append(P)
            if i % 3 == 0:  # o mapa quase pronto, com um critério mexido
                x = mapa_pronto()
                s = x["fluxos"][0]["etapas"][0]
                [lambda: None, lambda: s.update(status="val"), lambda: s.pop("critica_quem"), lambda: s["medidas"].pop("espera"),
                 lambda: s.update(dores=["solta"]), lambda: x.update(aceites=[{"quem": "Z", "data": "2026-12-01", "versao": 1}]),
                 lambda: x.update(aceites=[{"quem": "Z", "versao": 1, "mudou": "2026-12-02"}]), lambda: x["meta"].update(etapa="handoff"),
                 lambda: s.update(sistemas=["Papel"]), lambda: x["regras"][0].pop("dono")][i // 3 % 10]()
                casos.append({"tipo": "pend", "mapa": x})
                meus.append(M.calcular_pendencias(x))
        a, b = estado_aleatorio(rng, "Ana", base), estado_aleatorio(rng, rng.choice(["Bia", "Ana", "Caio"]), base)
        casos.append({"tipo": "juntar", "mapa": base, "a": a, "b": b})
        j = M.juntar_estados(a, b)
        meus.append(j)
        casos.append({"tipo": "validar", "mapa": base, "estado": j})
        bl_, rev, k = M.montar_validacao(base, copy.deepcopy(j))
        meus.append(M.simular(base, bl_))
    with tempfile.TemporaryDirectory() as t:
        arq = pathlib.Path(t) / "casos.json"
        arq.write_text(json.dumps(casos, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["node", str(AQUI / "ponte.js"), str(SKILL / "assets/mapa-as-is.html"), str(arq)], capture_output=True, text=True)
    ok(r.returncode == 0, "ponte.js roda", r.stderr)
    if r.returncode:
        return
    for i, (c, js, py) in enumerate(zip(casos, json.loads(r.stdout), meus)):
        if c["tipo"] == "blocos":
            ok(ordena(js["d"]) == ordena(py["d"]), f"caso {i}: mesmo mapa", dif(js["d"], py["d"]) + str(c["blocos"]))
            lim = lambda l: {re.sub(r"^Bloco \d+: |undefined|None| (?=\")", "", x) for x in l}  # noqa: E731
            ok(lim(js["erros"]) == lim(py["erros"]), f"caso {i}: mesmos erros", (js["erros"], py["erros"]))
            ok(len(lim(js["avisos"])) == len(lim(py["avisos"])), f"caso {i}: mesmos avisos", (js["avisos"], py["avisos"]))
            vg = [[x for x in y["avisos"] if x.startswith("Visão geral")] for y in (js, py)]
            ok(vg[0] == vg[1], f"caso {i}: mesmos avisos da Visão geral", vg)
        elif c["tipo"] == "pend":
            a = [(b["bloco"], b["minutos"], b["objetivos"], b["bloqueia"], b["entrevistado"]) for b in js["pauta"]]
            b = [(b["id"], b["minutos"], b["objetivos"], b["bloqueia"], b["entrevistado"]) for b in py["pauta"]]
            ok(a == b and js["etapa"] == py["etapa"] and js["progresso"]["completos"] == py["completos"] and js["progresso"]["total"] == py["total"], f"caso {i}: mesma pauta", (a, b))
            ok(ordena(js["prontidao"]) == ordena(py["prontidao"]), f"caso {i}: mesma prontidão", dif(js["prontidao"], py["prontidao"]))
        elif c["tipo"] == "juntar":
            ok({k: ordena(js[k]) for k in "vncq"} == {k: ordena(py[k]) for k in "vncq"}, f"caso {i}: mesma junção de votos", dif({k: js[k] for k in "vncq"}, {k: py[k] for k in "vncq"}))
        else:
            d1, d2 = copy.deepcopy(js["d"]), copy.deepcopy(py[0])
            for d in (d1, d2):
                v = d["validacao"]
                v["revisar"].sort()
                v["cards"] = sorted(({**x, "itens": sorted(map(str, ordena(x["itens"])))} for x in v["cards"]), key=lambda x: x["titulo"])
                for x in d["sessoes"]:
                    x["participantes"] = sorted(x.get("participantes") or [])
                    x["registrado_por"] = sorted(x.get("registrado_por") or [])
                    x.pop("resumo", None)
                for x in v["cards"]:
                    x["itens"] = [re.sub(r"validada\(s\): .*", "", y) for y in x["itens"]]
                v["descricao"] = "".join(sorted(v["descricao"]))
                for f in d["fluxos"]:
                    f["removidos"] = sorted(f.get("removidos") or [], key=lambda x: x["id"])
                    for e in f["etapas"]:
                        e.pop("col", None)
            ok(ordena(d1) == ordena(d2), f"caso {i}: mesma versão validada", dif(d1, d2))
    colas = [("dois blocos sem cercas", "Oi {x}\n" + json.dumps(B1) + "\ne\n" + json.dumps(bl(upsert={"kpis": [{"rotulo": "a", "valor": "1"}]})), 2),
             ("aspas curvas", "```json\n" + json.dumps(bl(set={"realimentacao": "r"})).replace('"', "”") + "\n```", 1),
             ("dois na mesma cerca", "```json\n" + json.dumps(bl(set={})) + "\n" + json.dumps(bl(set={})) + "\n```", 2)]
    with tempfile.TemporaryDirectory() as t:
        arq = pathlib.Path(t) / "c.json"
        arq.write_text(json.dumps([{"tipo": "colar", "mapa": EX, "texto": x[1]} for x in colas]), encoding="utf-8")
        r = subprocess.run(["node", str(AQUI / "ponte.js"), str(SKILL / "assets/mapa-as-is.html"), str(arq)], capture_output=True, text=True)
    for (nome, _, q), x in zip(colas, json.loads(r.stdout or "[]")):
        ok(len(x["blocos"]) == q, "colar: " + nome, x)


def dif(a, b, p=""):
    a, b = ordena(a), ordena(b)
    if isinstance(a, dict) and isinstance(b, dict):
        return "".join(dif(a.get(k), b.get(k), f"{p}.{k}") for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k))
    if isinstance(a, list) and isinstance(b, list) and len(a) != len(b):
        return f"\n    {p}: só no html={[x for x in a if x not in b]} | só no script={[x for x in b if x not in a]}"
    if isinstance(a, list) and isinstance(b, list):
        return "".join(dif(x, y, f"{p}[{i}]") for i, (x, y) in enumerate(zip(a, b)) if x != y)
    return f"\n    {p}: html={json.dumps(a, ensure_ascii=False)[:260]} | script={json.dumps(b, ensure_ascii=False)[:260]}"


def teste_pacote():
    print("7. Pacote")
    sys.path.insert(0, str(RAIZ / "ferramentas"))
    import conferir_limites
    import montar_skills
    linhas, erros = conferir_limites.conferir(["mapeador-as-is"])
    ok(linhas and not erros, "limites do Agent Builder", erros)
    ok(not [x for x in montar_skills.montar(True) if "mapeador-as-is" in str(x)], "script montado em dia com codigo/")
    da = json.loads((AGENTE / "pacote/declarativeAgent_0.json").read_text(encoding="utf-8"))
    g = importlib.util.spec_from_file_location("gerar_pacote", AGENTE / "codigo/gerar_pacote.py")
    G = importlib.util.module_from_spec(g)
    g.loader.exec_module(G)
    ok(all((G.PACOTE / n).read_text(encoding="utf-8") == G.texto(d) for n, d in G.montar().items()), "pacote em dia com gerar_pacote.py")
    ok(len(da["description"]) <= 1000, "descrição até 1.000 caracteres")
    ins = da["instructions"]
    ok(comando() in ins, "o comando das instruções é o mesmo do SKILL.md")
    ok("can't find '__main__' module" in ins and "não há mapa nesta conversa" in Sala().rodar({"acao": "ler"}), "instruções reconhecem script presente e ausente")
    b = json.loads(re.search(r"~~~json\n(.*?)~~~", ins, re.S)[1])
    b["projeto"] = "Plano B"
    for c, campo in (("pessoas", "nome"), ("personas", "nome"), ("sistemas", "nome"), ("fluxos", "nome"), ("etapas", "titulo"), ("kpis", "rotulo"), ("perguntas", "titulo")):
        b["upsert"][c][0][campo] = "x"
    b["upsert"]["kpis"][0]["valor"] = "1"
    b["upsert"]["perguntas"][0]["itens"][0]["texto"] = "x?"
    t = Sala().rodar({"acao": "novo", "projeto": "Plano B", "bloco": b})
    ok("GRAVADO" in t and "AVISOS" not in t, "o bloco do plano B grava sem erro nem aviso", t)
    for sk in da["agent_skills"]:
        md = (AGENTE / "pacote" / sk["folder"] / "SKILL.md").read_text(encoding="utf-8")
        for m in re.findall(r"~~~json\n(.*?)~~~", md, re.S):
            try:
                json.loads(m)
            except ValueError as e:
                ok(False, f"exemplo JSON em {sk['folder']}", (e, m[:200]))
    ok("null</script>" in (SKILL / "assets/mapa-as-is.html").read_text(encoding="utf-8"), "modelo do HTML em branco")


def teste_exemplos():
    print("8. Exemplos da skill de formato")
    md = (AGENTE / "pacote/skills/mapa-formato/SKILL.md").read_text(encoding="utf-8")
    s = Sala()
    pedidos = [json.loads(x) for x in re.findall(r"~~~json\n(.*?)~~~", md, re.S)]
    ok(len(pedidos) >= 3, "há exemplos")
    for i, p in enumerate(pedidos, 1):
        t = s.rodar(p)
        ok("GRAVADO: " in t and "AVISOS" not in t, f"exemplo {i} grava sem erro nem aviso", t)


if __name__ == "__main__":
    for t in (teste_comandos, teste_validacao, teste_duas_pastas, teste_posicao, teste_prontidao, teste_visao, teste_paridade, teste_pacote, teste_exemplos):
        if len(sys.argv) < 2 or t.__name__ in sys.argv[1:]:
            t()
    print(f"\n{N - len(FALHAS)} de {N} conferências passaram.")
    sys.exit(1 if FALHAS else 0)
