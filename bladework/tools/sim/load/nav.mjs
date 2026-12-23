import { world, system, Player, tick, ctl } from "@minecraft/server";
const pk=process.argv[2]; const L=console.log; console.warn=()=>{}; console.log=()=>{};ctl.on=false; await import(`./${pk}/main.js`); const N=await import(`./${pk}/nav.js`); console.log=L;
const d=world.getDimension("overworld"); ctl.jobs=1e9; let seed=7; Math.random=()=>(seed=(seed*1103515245+12345)&0x7fffffff)/0x7fffffff;
let n=0,ex=0,joins=0; const f0=N.Search.prototype.finish; N.Search.prototype.finish=function(){n++;ex+=this.expanded; if(this.join>=0)joins++; const r=f0.call(this); this.cost_=this.cost; return r;};
const g=N.graph(); L("graph",g.n,g.m);
const p=new Player("p0",d,{x:0,y:0,z:0}); d._e.add(p); world.afterEvents.playerSpawn.fire({player:p,initialSpawn:true});
const at=i=>({x:g.X[i]+.5,y:g.Y[i],z:g.Z[i]+.5}); const R=()=>Math.floor(Math.random()*g.n);
// quality: old route from a, stray to b near the route; tailed search against a fresh one
const cand=(q)=>N.nearNodes(q.x,q.y,q.z,6).map(o=>({i:o.i,c:o.d*1.2}));
let rows=[]; for(let k=0;k<60;k++){ const a=R(),b=R(); const s=new N.Search(cand(at(a)),cand(at(b))); s.step(1e9); if(!s.path)continue; const e0=s.expanded;
 const nds=s.path, mid=nds[Math.floor(nds.length*(.1+Math.random()*.6))], o=at(mid); o.x+=(Math.random()-.5)*60; o.z+=(Math.random()-.5)*60;
 const f=new N.Search(cand(o),cand(at(b))); f.step(1e9); const x=[e0,f.expanded,f.cost]; let ok=true;
 if(s.gc){ const t=new N.Search(cand(o),cand(at(b)),undefined,{at:new Map(s.path.map((n,i)=>[n,i])),nodes:s.path,gc:s.gc,total:s.cost}); t.step(1e9); x.push(t.expanded,t.cost);
  for(let i=1;i<t.path.length;i++){let e=false;for(let q=g.off[t.path[i-1]];q<g.off[t.path[i-1]+1];q++)if(g.to[q]===t.path[i])e=true;if(!e)ok=false;} x.push(ok, Math.abs(t.gc.at(-1)-t.cost)<200);} rows.push(x);}
const rr=rows.map(r=>r[4]/r[2]).sort((a,b)=>a-b); if(rows[0].length>4)L("ratio p50 p90 p95 max",rr[30],rr[54],rr[57],rr.at(-1),"abs worst",Math.max(...rows.map(r=>r[4]-r[2])));
const m=i=>rows.reduce((a,r)=>a+r[i],0)/rows.length; L(rows.length,"fresh expanded",m(1),"cost",m(2),rows[0].length>4?`tail expanded ${m(3)} cost ${m(4)} worst ratio ${Math.max(...rows.map(r=>r[4]/r[2]))} valid ${rows.every(r=>r[5])}`:"");
process.exit(0);
