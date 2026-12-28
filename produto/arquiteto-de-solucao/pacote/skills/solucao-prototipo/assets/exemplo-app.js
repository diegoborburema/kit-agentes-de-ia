// Exemplo fictício de protótipo: fila única de devoluções. Cobre RF-01 a RF-05.
var ALCADA = 30000;
var ETAPA = { aprovar: "Aguardando KAM", gerente: "Aguardando Gerente", coleta: "Em coleta", apta: "Apta ao crédito", creditada: "Creditada", recusada: "Recusada" };
var TOM = { aprovar: "laranja", gerente: "roxo", coleta: "turquesa", apta: "verde", creditada: "", recusada: "vermelho" };

function espera(intervalo) { return (intervalo - 1) / 2; }
function prazo(c, intervalo) { return c.dias + (c.etapa === "creditada" || c.etapa === "recusada" ? 0 : espera(intervalo)); }
function media(l, f) { return l.length ? l.reduce(function (s, x) { return s + f(x); }, 0) / l.length : 0; }
function achar(E, id) { return E.casos.filter(function (c) { return c.id === id; })[0]; }
function visiveis(E) { return E.casos.filter(function (c) { return (E.f.etapa === "todas" || c.etapa === E.f.etapa) && (E.f.motivo === "todos" || c.motivo === E.f.motivo); }); }

function detalhe(E, UI) {
  var c = achar(E, E.sel), hist = E.casos.filter(function (x) { return x.cliente === c.cliente && x.id !== c.id; });
  var decide = (c.etapa === "aprovar" && E.perfil === "KAM") || (c.etapa === "gerente" && E.perfil === "Gerente Comercial");
  return UI.selo(ETAPA[c.etapa], TOM[c.etapa]) +
    UI.kpis([{ rotulo: "Valor", valor: UI.moeda(c.valor) }, { rotulo: "Dias em aberto", valor: UI.num(c.dias) }, { rotulo: "Devoluções no ano", valor: UI.num(c.ano), delta: c.ano > 6 ? "acima da média de 6" : "dentro da média", bom: c.ano <= 6 }]) +
    UI.painel("Outras devoluções do cliente", UI.tabela({ colunas: [{ campo: "id", nome: "Caso" }, { campo: "motivo", nome: "Motivo" }, { campo: "valor", nome: "Valor", fmt: UI.moeda, num: true }], linhas: hist, vazio: "Nenhuma outra devolução na amostra." })) +
    UI.painel("Alçada", UI.calculo({ formula: "valor ≤ alçada do KAM", substituicao: UI.moeda(c.valor) + " ≤ " + UI.moeda(ALCADA), resultado: c.valor <= ALCADA ? "KAM decide" : "segue ao Gerente Comercial" })) +
    (decide ? UI.painel("Sua decisão", UI.campo({ campo: "motivoDecisao", rotulo: "Motivo (obrigatório)", tipo: "texto", exemplo: "Ex.: avaria comprovada por foto" }) + "<p>" + UI.botao("Aprovar", "decidir", { valor: "sim" }, { primario: true }) + " " + UI.botao("Recusar", "decidir", { valor: "nao" }) + "</p>") :
      UI.nota(c.etapa === "aprovar" || c.etapa === "gerente" ? "Troque o perfil no topo para " + (c.etapa === "gerente" ? "Gerente Comercial" : "KAM") + " para decidir." : "Este caso não aguarda decisão."));
}

App({
  titulo: "Fila de devoluções", chamada: "Do pedido ao crédito, em uma fila só",
  subtitulo: "Registre, decida com o histórico do cliente e libere o crédito todo dia.",
  perfis: ["Atendimento", "KAM", "Gerente Comercial", "Crédito"],
  estado: {
    f: { etapa: "todas", motivo: "todos" }, sel: null, motivoDecisao: "", intervalo: 7, volume: 1420,
    novo: { cliente: "Mercado Ipê", nf: "", motivo: "Avaria", valor: 1200 },
    casos: [
      { id: "D-101", cliente: "Mercado Ipê", motivo: "Avaria", valor: 4200, etapa: "aprovar", dias: 2, ano: 3 },
      { id: "D-102", cliente: "Rede Jatobá", motivo: "Erro de pedido", valor: 12800, etapa: "apta", dias: 15, ano: 8 },
      { id: "D-103", cliente: "Atacado Cedro", motivo: "Vencimento", valor: 30000, etapa: "aprovar", dias: 4, ano: 5 },
      { id: "D-104", cliente: "Rede Jatobá", motivo: "Avaria", valor: 30001, etapa: "aprovar", dias: 1, ano: 8 },
      { id: "D-105", cliente: "Empório Lapacho", motivo: "Erro de pedido", valor: 2100, etapa: "coleta", dias: 9, ano: 1 },
      { id: "D-106", cliente: "Mercado Ipê", motivo: "Vencimento", valor: 6900, etapa: "creditada", dias: 21, ano: 3 },
      { id: "D-107", cliente: "Atacado Cedro", motivo: "Avaria", valor: 48500, etapa: "gerente", dias: 6, ano: 5 },
      { id: "D-108", cliente: "Super Angico", motivo: "Erro de pedido", valor: 3300, etapa: "apta", dias: 17, ano: 2 },
      { id: "D-109", cliente: "Super Angico", motivo: "Avaria", valor: 900, etapa: "recusada", dias: 5, ano: 2 },
      { id: "D-110", cliente: "Empório Lapacho", motivo: "Avaria", valor: 7600, etapa: "coleta", dias: 11, ano: 1 },
      { id: "D-111", cliente: "Rede Jatobá", motivo: "Vencimento", valor: 15400, etapa: "apta", dias: 14, ano: 8 },
      { id: "D-112", cliente: "Atacado Cedro", motivo: "Erro de pedido", valor: 5200, etapa: "creditada", dias: 19, ano: 5 }
    ]
  },
  abas: [
    { id: "painel", nome: "Painel", render: function (E, UI) {
      var l = visiveis(E), ab = l.filter(function (c) { return c.etapa !== "creditada" && c.etapa !== "recusada"; }), por = {};
      ab.forEach(function (c) { por[c.etapa] = (por[c.etapa] || 0) + c.valor; });
      return UI.kpis([{ rotulo: "Casos em aberto", valor: UI.num(ab.length) }, { rotulo: "Valor em aberto", valor: UI.moeda(ab.reduce(function (s, c) { return s + c.valor; }, 0)) },
        { rotulo: "Dias em aberto (média)", valor: UI.num(media(ab, function (c) { return c.dias; }), 1), delta: "meta: 10 dias", bom: media(ab, function (c) { return c.dias; }) <= 10 },
        { rotulo: "Prontos para crédito", valor: UI.num(l.filter(function (c) { return c.etapa === "apta"; }).length) }]) +
        UI.grade("12", [UI.painel("Onde o valor está parado", ab.length ? UI.barras(Object.keys(por).map(function (k) { return { nome: ETAPA[k], valor: por[k] }; }), { fmt: UI.moeda }) : UI.nota("Nada em aberto neste filtro.")),
          UI.painel("Casos", UI.campos([UI.campo({ campo: "f.etapa", rotulo: "Etapa", tipo: "lista", opcoes: [{ valor: "todas", nome: "Todas" }].concat(Object.keys(ETAPA).map(function (k) { return { valor: k, nome: ETAPA[k] }; })) }), UI.campo({ campo: "f.motivo", rotulo: "Motivo", tipo: "lista", opcoes: [{ valor: "todos", nome: "Todos" }, "Avaria", "Erro de pedido", "Vencimento"] })]) + "<br>" +
            UI.tabela({ colunas: [{ campo: "id", nome: "Caso" }, { campo: "cliente", nome: "Cliente" }, { campo: "valor", nome: "Valor", fmt: UI.moeda, num: true }, { campo: "dias", nome: "Dias", num: true }, { campo: "etapa", nome: "Etapa", html: function (c) { return UI.selo(ETAPA[c.etapa], TOM[c.etapa]); } }], linhas: l, acao: "abrir", selecionado: E.sel }), { ajuda: "Clique em um caso para ver o histórico e decidir. RF-02, RF-04" })]);
    } },
    { id: "registrar", nome: "Registrar", render: function (E, UI) {
      return UI.painel("Novo pedido de devolução", UI.campos([UI.campo({ campo: "novo.cliente", rotulo: "Cliente", tipo: "lista", opcoes: ["Mercado Ipê", "Rede Jatobá", "Atacado Cedro", "Empório Lapacho", "Super Angico"] }), UI.campo({ campo: "novo.nf", rotulo: "Número da NF", exemplo: "Ex.: 45812" }), UI.campo({ campo: "novo.motivo", rotulo: "Motivo", tipo: "lista", opcoes: ["Avaria", "Erro de pedido", "Vencimento"] }), UI.campo({ campo: "novo.valor", rotulo: "Valor (R$)", tipo: "numero", min: 1, max: 500000 })]) + "<p>" + UI.botao("Registrar pedido", "registrar", {}, { primario: true }) + "</p>", { ajuda: "Sem NF, o pedido não avança. RF-01" }) +
        UI.nota("Vai para " + (E.novo.valor <= ALCADA ? "o KAM decidir." : "o KAM e depois o Gerente Comercial, por passar de " + UI.moeda(ALCADA) + "."));
    } },
    { id: "credito", nome: "Crédito do dia", render: function (E, UI) {
      var l = E.casos.filter(function (c) { return c.etapa === "apta"; });
      return UI.kpis([{ rotulo: "Aptas hoje", valor: UI.num(l.length) }, { rotulo: "Valor a liberar", valor: UI.moeda(l.reduce(function (s, c) { return s + c.valor; }, 0)) }, { rotulo: "Já creditadas", valor: UI.num(E.casos.filter(function (c) { return c.etapa === "creditada"; }).length) }]) +
        UI.painel("Lista de aptas", UI.tabela({ colunas: [{ campo: "id", nome: "Caso" }, { campo: "cliente", nome: "Cliente" }, { campo: "valor", nome: "Valor", fmt: UI.moeda, num: true }, { campo: "dias", nome: "Dias", num: true }, { campo: "x", nome: "", html: function (c) { return UI.botao("Liberar crédito", "liberar", { id: c.id }, { primario: true, desabilitado: E.perfil !== "Crédito" }); } }], linhas: l, vazio: "Tudo liberado hoje." }), { ajuda: (E.perfil === "Crédito" ? "" : "Troque o perfil para Crédito para liberar. ") + "Entrada no estoque e NF escriturada. RF-03" });
    } },
    { id: "simular", nome: "Simulação", render: function (E, UI) {
      var ab = E.casos.filter(function (c) { return c.etapa !== "recusada" && c.etapa !== "creditada"; }), hoje = media(ab, function (c) { return prazo(c, 7); }), novo = media(ab, function (c) { return prazo(c, E.intervalo); });
      return UI.grade("12", [UI.painel("Cenário", UI.campo({ campo: "intervalo", rotulo: "Liberar crédito a cada", tipo: "faixa", min: 1, max: 14, unidade: " dia(s)" }) + "<br>" + UI.campo({ campo: "volume", rotulo: "Devoluções por mês", tipo: "numero", min: 1, max: 10000 }), { ajuda: "Referência: lote a cada 7 dias. RF-05" }),
        UI.painel("Referência × cenário", UI.kpis([{ rotulo: "Hoje", valor: UI.num(hoje, 1) + " dias" }, { rotulo: "Cenário", valor: UI.num(novo, 1) + " dias" }, { rotulo: "Diferença", valor: UI.num(novo - hoje, 1) + " dias", delta: novo < hoje ? "mais rápido" : novo > hoje ? "mais lento" : "igual", bom: novo === hoje ? null : novo < hoje }]) + UI.linhas({ rotulos: ["1", "3", "5", "7", "10", "14"], series: [{ nome: "Espera média pelo lote (dias), por intervalo", valores: [1, 3, 5, 7, 10, 14].map(espera) }], limite: espera(E.intervalo), nomeLimite: "Cenário escolhido", fmt: function (v) { return UI.num(v, 1); } }))]) +
        UI.painel("Como calculamos", UI.calculo({ formula: "espera média = (intervalo − 1) ÷ 2", substituicao: "(" + E.intervalo + " − 1) ÷ 2", resultado: UI.num(espera(E.intervalo), 1) + " dias", passos: ["Hoje: (7 − 1) ÷ 2 = 3,0 dias de espera.", "Cenário: " + UI.num(espera(E.intervalo), 1) + " dias. Diferença: " + UI.num(espera(E.intervalo) - 3, 1) + " dias por devolução.", "No mês: " + UI.num(E.volume) + " × " + UI.num(espera(E.intervalo) - 3, 1) + " = " + UI.num(E.volume * (espera(E.intervalo) - 3)) + " dias de espera somados."] }) + "<p>" + UI.botao("Registrar este cenário", "cenario", {}, { primario: true }) + "</p>");
    } },
    { id: "historico", nome: "Decisões", render: function (E, UI) { return UI.painel("Histórico de decisões", UI.historico(E.historico), { ajuda: "Tudo o que foi registrado, decidido, liberado ou simulado nesta demonstração." }); } }
  ],
  acoes: {
    abrir: function (E, d, UI) { E.sel = d.id; E.motivoDecisao = ""; UI.abrir("Caso " + d.id + " · " + achar(E, d.id).cliente, detalhe); },
    decidir: function (E, d, UI) {
      var c = achar(E, E.sel);
      if (!E.motivoDecisao.trim()) throw new Error("Escreva o motivo antes de decidir.");
      c.etapa = d.valor === "nao" ? "recusada" : c.etapa === "aprovar" && c.valor > ALCADA ? "gerente" : "coleta";
      UI.registrar(c.id + ": " + (d.valor === "nao" ? "recusada" : c.etapa === "gerente" ? "encaminhada ao Gerente Comercial" : "aprovada") + ". Motivo: " + E.motivoDecisao);
      E.motivoDecisao = ""; UI.fechar(); UI.avisar(c.id + ": " + ETAPA[c.etapa]);
    },
    registrar: function (E, d, UI) {
      if (!/^\d{3,}$/.test(E.novo.nf)) throw new Error("Informe o número da NF, só com dígitos.");
      var id = "D-" + (101 + E.casos.length);
      E.casos.unshift({ id: id, cliente: E.novo.cliente, motivo: E.novo.motivo, valor: E.novo.valor, etapa: "aprovar", dias: 0, ano: E.casos.filter(function (c) { return c.cliente === E.novo.cliente; }).length + 1 });
      E.novo.nf = ""; UI.registrar(id + ": pedido registrado para " + E.novo.cliente); UI.ir("painel"); UI.avisar(id + " registrada");
    },
    liberar: function (E, d, UI) { achar(E, d.id).etapa = "creditada"; UI.registrar(d.id + ": crédito liberado"); UI.avisar("Crédito de " + d.id + " liberado"); },
    cenario: function (E, d, UI) { UI.registrar("Cenário: crédito a cada " + E.intervalo + " dia(s), espera média de " + UI.num(espera(E.intervalo), 1) + " dias"); UI.avisar("Cenário registrado em Decisões"); }
  }
});
