/* Offline JavaScript calculation/event regression; a mock DOM, not a visual browser test. */
"use strict";
const fs=require("fs"),vm=require("vm"),assert=require("assert"),path=require("path");
const root=path.resolve(__dirname,"..");
const html=fs.readFileSync(path.join(root,"docs/lab.html"),"utf8");
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
assert.strictEqual(script,fs.readFileSync(path.join(root,"tools/lab.js"),"utf8"));
const nodes={};
for(const m of html.matchAll(/\bid="([^"]+)"/g))nodes[m[1]]={value:"",textContent:"",innerHTML:"",event:{},addEventListener(k,fn){this.event[k]=fn;}};
const controls=[];
for(const m of html.matchAll(/<input\s+id="([^"]+)"[^>]*>/g)){
 const tag=m[0],id=m[1],a=k=>tag.match(new RegExp(k+'="([^"]+)"'))?.[1];
 nodes[id].value=a("value");controls.push({id,initial:a("value"),tests:[a("min"),a("value"),a("max")]});
}
for(const m of html.matchAll(/<select\s+id="([^"]+)"[^>]*>([\s\S]*?)<\/select>/g)){
 const opts=[...m[2].matchAll(/<option([^>]*)value="([^"]+)"([^>]*)>/g)];
 const initial=(opts.find(o=>(o[1]+o[3]).includes("selected"))||opts[0])[2];
 nodes[m[1]].value=initial;controls.push({id:m[1],initial,tests:opts.map(o=>o[2])});
}
let compact=false;
const win={matchMedia(){return {matches:compact}},addEventListener(k,fn){this[k]=fn}};
const ctx=vm.createContext({document:{getElementById:id=>nodes[id]},window:win,console,Math,Number});
vm.runInContext(script,ctx);
const run=q=>vm.runInContext(q,ctx);
function check(){for(const id of ["p31","p32","p33","p34","p35","p36","p37","p38","pAge"]){assert(nodes[id].innerHTML.includes("<svg"));assert(!/NaN|Infinity|undefined/.test(nodes[id].innerHTML),id);}for(const id of ["m31","m32","m33","m34","m35","m36","m37","m38","mAge"]){assert(nodes[id].innerHTML.includes("metric"));assert(!/NaN|Infinity|undefined/.test(nodes[id].innerHTML),id);}}
check();
assert(Math.abs(run("joint(100,6,1)")-.1180901743162)<1e-8);
assert(Math.abs(run("joint(100,6,2)")-.0594595298918)<1e-8);
assert(Math.abs(run("pdp(0)")-1)<1e-12);
assert(Math.abs(run("rice(.1,0)-ray(.1)"))<1e-12);
assert(Math.abs(run("berRay(10)-berMrc(10,1)"))<1e-9);
assert(Math.abs(run("stale(1,0)-stale(0,0)"))<1e-12);
let count=0;
for(const c of controls){for(const v of c.tests){nodes[c.id].value=v;nodes[c.id].event.input();check();count++;}nodes[c.id].value=c.initial;nodes[c.id].event.input();}
compact=true;win.resize();check();assert(nodes.p31.innerHTML.includes('viewBox="0 0 440 315"'));
compact=false;win.resize();check();assert(nodes.p31.innerHTML.includes('viewBox="0 0 660 315"'));
console.log("PASS: "+count+" control states; default numerical references; compact/wide chart branches; no invalid SVG values. Mock DOM, not visual browser rendering.");
