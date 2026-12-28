// Roda no Node o motor do painel (o JavaScript de assets/painel.html) e devolve o resultado das mesmas funções que o
// painel.py implementa. Uso: node ponte.js painel.html casos.json
const fs=require("fs"),vm=require("vm");
const html=fs.readFileSync(process.argv[2],"utf8"),casos=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));
const js=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
js.forEach(c=>new vm.Script(c));  // erro de sintaxe em qualquer script do painel para aqui
const ctx={module:{}};vm.runInNewContext(js.find(c=>c.includes("var MOTOR=")),ctx);
const M=ctx.module.exports;
console.log(JSON.stringify(casos.map(c=>{
 if(c.tipo==="tabelas")return M.TABELAS;
 if(c.tipo==="importar"){const d=M.clone(c.dados),r=M.importarMapa(d,c.mapa);return {dados:d,avisos:r.avisos}}
 if(c.tipo==="aplicar"){const r=M.aplicar(c.dados,c.bloco,c.inicial);return {dados:r.dados,erros:r.erros,mudou:r.mudou,avisos:r.avisos}}
 if(c.tipo==="conferir")return M.conferir(c.dados);
 if(c.tipo==="prompt")return M.gerarPrompt(c.dados);
 if(c.tipo==="contexto")return M.contexto(c.dados);
 if(c.tipo==="interpretar")return M.interpretar(c.texto);
})));
