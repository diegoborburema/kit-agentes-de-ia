// Roda o JavaScript do mapa (assets/mapa-as-is.html) no Node, com um DOM de mentira, e devolve o resultado das mesmas
// funções que o script Python implementa. Uso: node ponte.js mapa-as-is.html casos.json
const fs=require("fs"),vm=require("vm");
const html=fs.readFileSync(process.argv[2],"utf8"),casos=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));
const js=/<script>([\s\S]*?)<\/script>/.exec(html)[1];
function rodar(mapa,estado,fn){
 const nada=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>"":k===Symbol.iterator?undefined:k==="length"?0:k==="textContent"?"":nada,set:()=>true,apply:()=>nada});
 const doc=new Proxy({},{get:(t,k)=>k==="querySelector"?s=>s==="#map-data"?{textContent:JSON.stringify(mapa)}:s==="#map-state"?{textContent:JSON.stringify(estado||{})}:nada:k==="documentElement"?{outerHTML:"",style:nada}:nada});
 const ls={},st={getItem:k=>k in ls?ls[k]:null,setItem:(k,v)=>{ls[k]=String(v)},removeItem:k=>{delete ls[k]}};
 const ctx={document:doc,localStorage:st,sessionStorage:st,location:{hash:"",reload(){}},navigator:{},console,setTimeout(){},clearTimeout(){},setInterval(){},clearInterval(){},requestAnimationFrame(){},Blob:function(){},URL:{},FileReader:function(){},MutationObserver:function(){this.observe=function(){}}};
 ctx.window=new Proxy(ctx,{get:(t,k)=>k in t?t[k]:k==="innerWidth"?1400:k==="addEventListener"?()=>{}:undefined});
 let out;ctx.__fn=api=>{out=fn(api)};
 const fim=js.lastIndexOf("})();");
 vm.runInNewContext(js.slice(0,fim)+"\n__fn({simular:simular,calcPend:calcPend,mergeInto:mergeInto,store:store,raw:RAWTXT,lerBlocos:lerBlocos,validar:function(){var r=null;mostrarPrevia=function(R,b,t,o){r={d:R.d,erros:R.erros}};aplicarValidacoes();return r}});\n"+js.slice(fim),ctx);
 return out}
const limpa=o=>JSON.parse(JSON.stringify(o));
console.log(JSON.stringify(casos.map(c=>{
 if(c.tipo==="blocos")return limpa(rodar(c.mapa,{},a=>{const r=a.simular(JSON.parse(a.raw),c.blocos);return {d:r.d,erros:r.erros,avisos:r.avisos}}));
 if(c.tipo==="pend")return limpa(rodar(c.mapa,{},a=>a.calcPend(JSON.parse(a.raw))));
 if(c.tipo==="juntar")return limpa(rodar(c.mapa,c.a,a=>a.mergeInto(a.store,c.b)));
 if(c.tipo==="validar")return limpa(rodar(c.mapa,c.estado,a=>a.validar()));
 if(c.tipo==="colar")return limpa(rodar(c.mapa,{},a=>a.lerBlocos(c.texto)));
})));
