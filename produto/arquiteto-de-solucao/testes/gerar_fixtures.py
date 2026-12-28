"""Gera o exemplo.html, o painel-em-branco.html e as fixtures da bateria, a partir do mapa de teste do Mapeador. Tudo fictício.

Uso, na raiz do repositório:  python produto/arquiteto-de-solucao/testes/gerar_fixtures.py

- mapa_devolucoes_v3.html: o mapa v2 do Mapeador com uma dor nova e o aceite da v2 derrubado, para o cenário C.
- painel_devolucoes_r01.html: o painel logo depois da importação do mapa v2, com três dores priorizadas.
"""
import copy
import importlib.util
import json
import pathlib
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
AGENTE = AQUI.parent
FIX = AQUI / "fixtures"
MAPA = AGENTE.parent / "mapeador-as-is/testes/fixtures/mapa_devolucoes_v2.html"
spec = importlib.util.spec_from_file_location("painel", AGENTE / "pacote/skills/solucao-entrega/scripts/painel.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def em_branco():
    """O modelo vazio, com o kit do protótipo dentro: serve para colar blocos onde o script não roda."""
    kit = json.dumps(P.achar_asset(P.KIT), ensure_ascii=False).replace("<", "\\u003c")
    return P.RE_KIT.sub(lambda m: m[1] + kit + m[3], P.achar_asset(P.MODELO), count=1)


def main():
    FIX.mkdir(exist_ok=True)
    html = MAPA.read_text(encoding="utf-8")
    base = json.loads(P.RE_MAPA.search(html)[1])

    v3 = copy.deepcopy(base)
    v3["meta"].update(versao=3, revisao=1, data="2026-12-28")
    v3["fluxos"][0]["etapas"][0]["dores"].append({"texto": "Cliente liga duas vezes para confirmar que o pedido foi registrado", "impacto": "medio", "quanto": "1 em 4 pedidos"})
    v3["aceites"] = [{"quem": "Fernanda", "papel": "Gerente de Customer Service", "versao": 2, "data": "2026-12-10", "ressalvas": "A alçada do Gerente Comercial fecha em janeiro", "mudou": True}]
    texto = json.dumps(v3, ensure_ascii=False).replace("<", "\\u003c")
    (FIX / "mapa_devolucoes_v3.html").write_text(
        P.RE_MAPA.sub(lambda m: f'<script id="map-data" type="application/json">{texto}</script>', html, count=1), encoding="utf-8", newline="\n")

    d = P.vazio(base["meta"]["projeto"])
    P.importar_mapa(d, {"mapa": base})
    achar = lambda trecho: next(r["texto"] for r in d["registros"] if trecho in str(r.get("texto")))
    d, erros, _, _ = P.aplicar(d, {
        "meta": {"manchete": "Do pedido de devolução ao crédito, sem espera de lote", "resumo": "Exemplo fictício, só com a etapa 1.", "area": base["meta"]["area"]},
        "registros": [
            {"id": "OBJ-01", "titulo": "Creditar o cliente mais rápido", "indicador": "Dias entre a solicitação e o crédito", "meta": "10 dias", "estado": "hipotese"},
            {"id": "DOR-01", "de": achar("Lote semanal"), "titulo": "Crédito espera o lote semanal", "impacto": "alto", "urgencia": "alto", "onda": "agora", "ordem": 1,
             "racional": "É a maior espera medida no mapa e não depende de sistema novo.", "beneficio": "Até 7 dias a menos por devolução.", "vinculos": ["OBJ-01"]},
            {"id": "DOR-02", "de": achar("Aprovação por e-mail sem histórico"), "titulo": "KAM aprova sem ver o histórico", "impacto": "alto", "urgencia": "medio", "onda": "agora", "ordem": 2,
             "racional": "Toda devolução passa por aqui.", "beneficio": "Decisão no mesmo dia.", "vinculos": ["OBJ-01"]},
            {"id": "DOR-03", "de": achar("CFOP incorreto"), "titulo": "NF recusada por CFOP incorreto", "impacto": "medio", "urgencia": "baixo", "onda": "fora", "racional": "Já é tratada em outro projeto."},
        ]}, True)
    assert not erros, erros
    d["meta"]["revisao"] = 1
    d["historico"].append({"revisao": "r01", "texto": "Primeira versão do painel"})
    (FIX / "painel_devolucoes_r01.html").write_text(P.embutir(P.achar_asset(P.MODELO), d, None), encoding="utf-8", newline="\n")
    ex = json.loads(P.achar_asset(P.EXEMPLO))
    (AGENTE / "exemplo.html").write_text(P.embutir(P.achar_asset(P.MODELO), ex["painel"], ex["prototipo"]), encoding="utf-8", newline="\n")
    (AGENTE / "painel-em-branco.html").write_text(em_branco(), encoding="utf-8", newline="\n")
    for p in sorted(FIX.iterdir()):
        print("gravado:", p.name)


if __name__ == "__main__":
    main()
