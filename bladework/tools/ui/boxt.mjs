// The storage in the menu:   node boxt.mjs <pack> <lang> <out.json>
import { readFileSync, writeFileSync } from "node:fs"; import * as UI from "@minecraft/server-ui"; import { world, Player, tick, ctl, ItemStack } from "@minecraft/server";
const [,, pack, lang, out] = process.argv, L0=console.log; console.log=()=>{}; const errs=[]; console.warn=(...a)=>errs.push(a.join(" ")); let bad=0; const ok=(c,t)=>{ if(!c) bad++; L0(c?"ok  ":"FAIL",t); };
const L=new Map(readFileSync(lang,"utf8").split(/\r?\n/).filter(l=>l.includes("=")).map(l=>{const i=l.indexOf("=");return[l.slice(0,i),l.slice(i+1)]})); const tx=v=>v==null?"":typeof v!=="object"?String(v):v.rawtext?v.rawtext.map(tx).join(""):v.translate!==undefined?(L.get(v.translate)??v.translate):v.text??"";
const forms=[]; let ans=[]; const P=UI.ActionFormData.prototype; P.title=function(t){this.r={title:tx(t),body:"",buttons:[]};return this}; P.body=function(){return this}; P.button=function(t,i){this.r.buttons.push([tx(t),i??""]);return this};
P.show=async function(){ forms.push(this.r); await tick(2); const a=ans.shift(); const i=a===undefined?-1:typeof a==="number"?a:this.r.buttons.findIndex(b=>a.test(b[0].replace(/§./g,""))); return i<0?{canceled:true,cancelationReason:"UserClosed"}:{canceled:false,selection:i}; };
await import(`./${pack}/main.js`); const d=world.getDimension("overworld"); ctl.jobs=40; const p=new Player("모험가",d,{x:0,y:0,z:0}); d._e.add(p); p._max=p._hp=100; world.afterEvents.playerSpawn.fire({player:p,initialSpawn:true}); await tick(80);
const bag=p.getComponent("minecraft:inventory").container; for(let i=0;i<36;i++) if(i!==7&&i!==8) bag.setItem(i,undefined);
const q=new Player("상자",d,{x:900,y:0,z:0}); const chest=q.getComponent("minecraft:inventory").container; chest.size=27; for(let i=0;i<36;i++) chest.setItem(i,undefined);
// as the game does it: what is read is a copy; a thing with a limit of one does not stack
for (const c of [bag,chest]) { const it=c.items, cp=(x)=>x&&x.clone?(()=>{const o=x.clone();o.maxAmount=x.maxAmount;return o})():x; c.getItem=(i)=>cp(it[i]); c.setItem=(i,v)=>{it[i]=v?cp(v):undefined}; c.moveItem=(i,k,to)=>{ if(to.items[k]) throw new Error("not empty"); to.items[k]=it[i]; it[i]=undefined; }; c.addItem=(v)=>{for(let i=0;i<36;i++) if(!it[i]){it[i]=cp(v);return} return v}; }
ItemStack.prototype.isStackableWith=function(o){return this.maxAmount>1&&o.typeId===this.typeId};
const V=globalThis.__rpgVChest, ent={isValid:true,getComponent:()=>({container:chest})}; let s=null, closed=0, real=0; V.openPage=(who,page,t,quiet)=>{ if(!quiet){real++;return true} s={ent,ownerId:who.id,page}; return true}; V.sessionOf=()=>s; V.closeOf=()=>{ if(s) closed++; s=null; }; V.pagesOf=()=>2; V.sortOpen=()=>true;
const put=(c,i,id,n)=>{ const x=new ItemStack(id,n); if(/sword|bow|chestplate/.test(id)) x.maxAmount=1; c.setItem(i,x); }; const sum=(id)=>{let n=0; for(const c of [bag,chest]) for(let i=0;i<36;i++){const it=c.getItem(i); if(it?.typeId===id) n+=it.amount} return n;}; const at=(c,i)=>{const it=c.getItem(i);return it?`${it.typeId.split(":")[1]}x${it.amount}`:"-"};
put(bag,9,"minecraft:iron_ingot",40); put(bag,10,"rpg:cheongryong_sword",1); put(bag,0,"minecraft:oak_log",64); put(chest,0,"minecraft:iron_ingot",50); put(chest,3,"minecraft:emerald",9);
const K=(await import(`./${pack}/uikit.js`)).PLACE, C=K["[HG1]"][0], B=K["[I]"][0], M=await import(`./${pack}/menu.js`);
const go=async(...a)=>{ans=a; forms.length=0; await M.openHome(p); await tick(6);};
await go(/가상 상자/); ok(forms.at(-1).title.includes("[VC]"),"opens from the menu: "+forms.at(-1).title); ok(closed===1,"saved when the window is shut");
await go(/가상 상자/,B); ok(at(bag,9)==="-"&&at(chest,0)==="iron_ingotx64"&&at(chest,1)==="iron_ingotx26","iron goes in, joined: "+[at(chest,0),at(chest,1)]); ok(sum("minecraft:iron_ingot")===90,"none lost"); L0(forms.at(-1).buttons.filter(b=>/^\[(S|W)/.test(b[0])));
await go(/가상 상자/,/절반/,C); ok(at(chest,0)==="iron_ingotx32"&&at(bag,9)==="iron_ingotx32","half comes out: "+[at(chest,0),at(bag,9)]); await go(/가상 상자/,/하나/,C,C); ok(at(bag,9)==="iron_ingotx34","one and one: "+at(bag,9)); ok(sum("minecraft:iron_ingot")===90,"none lost");
await go(/가상 상자/,/하나/,B+27); ok(at(bag,0)==="-"&&sum("minecraft:oak_log")===64,"from the slots at hand");
await go(/가상 상자/,B+1); ok(sum("rpg:cheongryong_sword")===1,"the hidden weapon: "+forms.at(-1).buttons[K["[W]"][0]][0]);
const m7=at(bag,8); await go(/가상 상자/,B+35); ok(at(bag,8)===m7,"the menu's thing stays "+m7);
await go(/가상 상자/,/모두 꺼내기/); ok(at(chest,0)==="-"&&sum("minecraft:iron_ingot")===90&&sum("minecraft:emerald")===9,"all out");
for(let i=9;i<36;i++) if(!bag.getItem(i)) put(bag,i,"minecraft:bow",1); for(let i=0;i<7;i++) if(!bag.getItem(i)) put(bag,i,"minecraft:bow",1); put(chest,5,"minecraft:diamond",7); await go(/가상 상자/,C+5); ok(at(chest,5)==="diamondx7","no room: "+forms.at(-1).buttons[K["[W]"][0]][0]);
await go(/가상 상자/,/2번 상자/); ok(/2번/.test(forms.at(-1).title),"the second chest "+forms.at(-1).title); await go(/가상 상자/,/3번 상자/); ok(!forms.at(-1).title.includes("[VC]"),"a locked one asks for its price: "+forms.at(-1).title);
await go(/가상 상자/,/끌어 옮기기/); ok(real===1,"the game's own chest"); await go(/가상 상자/,/^\[BACK\]/); ok(forms.at(-1).title.includes("[HUB]"),"back to the menu");
put(chest,0,"rpg:enh_stone_1",12); put(chest,1,"minecraft:golden_apple",5); put(chest,2,"minecraft:diamond_chestplate",1); put(chest,9,"minecraft:oak_log",64); put(chest,10,"minecraft:grass_block",22); await go(/가상 상자/,C+5); const f=forms.at(-1); f.name="box"; writeFileSync(out,JSON.stringify([f]));
L0([...new Set(errs)].slice(0,6)); L0(bad?bad+" failed":"all passed"); process.exit(bad?1:0);
