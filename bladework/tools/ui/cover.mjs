// the empty page under the windows:   node cover.mjs <pack>
import * as UI from "@minecraft/server-ui"; import { world, Player, tick, ctl } from "@minecraft/server";
const L0=console.log; console.log=()=>{}; console.warn=()=>{}; let bad=0; const ok=(c,t)=>{ if(!c) bad++; L0(c?"ok  ":"FAIL",t); };
let ans=[]; const P=UI.ActionFormData.prototype; let open=0, hold=null;
P.title=function(t){this._t=t;return this}; P.body=function(){return this}; P.button=function(t){(this._b??=[]).push(typeof t==="string"?t:t.rawtext.map(x=>x.text??"").join(""));return this};
P.show=async function(){ open++; seen.push([this._t,page]); const a=ans.shift(); await tick(a?.wait??3); const i=!a?-1:this._b.findIndex(b=>a.re.test(b)); return i<0?{canceled:true,cancelationReason:"UserClosed"}:{canceled:false,selection:i}; };
const seen=[]; let page="-"; const log=[];
await import(`./${process.argv[2]}/main.js`); const d=world.getDimension("overworld"); ctl.jobs=40;
const p=new Player("모험가",d,{x:0,y:0,z:0}); d._e.add(p); p._max=p._hp=100; world.afterEvents.playerSpawn.fire({player:p,initialSpawn:true}); await tick(80);
const sd=Object.getPrototypeOf(p.onScreenDisplay), o=p.onScreenDisplay.setTitle; let mm=0;
const wrap=(t)=>{ const s=typeof t==="string"?t:""; if(s.startsWith("!gh")){page=s[3];log.push(page);} if(s.startsWith("!mm")) mm++; };
const base=p.onScreenDisplay; const orig=sd.setTitle??base.setTitle; const f=function(t,o2){wrap(t);return orig.call(this,t,o2)}; if(Object.hasOwn(base,"setTitle")) base.setTitle=f; else sd.setTitle=f;
const m=await import(`./${process.argv[2]}/menu.js`);
ans=[{re:/보스도감/},{re:/^\[T\].*끝자락|^\[T\]\S*바깥/},{re:/^\[CLOSE\]/}]; await m.openHome(p); const at=log.length; ok(seen.length===3,"three windows "+JSON.stringify(seen.map(x=>x[0].slice(0,24)))); ok(seen.every(x=>x[1]==="1"),"the page lies under each: "+seen.map(x=>x[1])); ok(!log.slice(0,at-1).includes("0"),"never taken away between them "+log); ok(page==="0","gone the moment it is closed");
await tick(60); ok(page==="0","and stays gone"); seen.length=0; log.length=0;
ans=[{re:/전체 지도/},{re:/^$/},]; ans[1]={re:/xx/}; await m.openHome(p); ok(seen.at(-1)[1]==="3","the map: only the dark "+seen.map(x=>x[1])); await tick(60); ok(page==="0","gone after the map");
seen.length=0; ans=[{re:/손에 들기|아이템 정보/},{re:/xx/}]; await m.openHome(p); ok(seen.at(-1)[1]==="2","the bag's own page "+seen.map(x=>x[1])); await tick(10);
mm=0; await tick(60); const free=mm; let done=false; ans=[{re:/xx/,wait:60}]; mm=0; const w=m.openHome(p); let k=0; await w; const held=mm; ok(true,"small map: "+free+" titles in 60 ticks alone, "+held+" under a window"); ok(held<=1,"the small map rests under a window"); await tick(60); ok(page==="0","gone at the end");
L0(bad?bad+" failed":"all passed"); process.exit(bad?1:0);
