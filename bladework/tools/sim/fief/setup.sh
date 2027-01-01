# usage: setup.sh <work dir> <scripts dir>
set -e; d=$1; q=$2; mkdir -p $d/node_modules/@minecraft/server; here=$(dirname $0)
cp $q/fief*.js $q/castle_data.js $q/castle.js $q/admin_fief.js $d/; cp $here/fake_server.mjs $d/node_modules/@minecraft/server/index.js; cp $here/*.mjs $d/
echo '{"type":"module"}' > $d/package.json; echo '{"name":"@minecraft/server","type":"module","main":"index.js"}' > $d/node_modules/@minecraft/server/package.json
echo 'import { shown } from "@minecraft/server"; export class ActionFormData { constructor(){this.b=[];} title(t){this.t=t;return this;} body(t){this.x=t;return this;} button(t){this.b.push(t);return this;} async show(p){ const f=p.answers?.shift(); const i=f===undefined?-1:this.b.findIndex((v)=>v.includes(f)); shown.push({title:this.t,body:this.x,buttons:this.b}); return i<0?{canceled:true}:{canceled:false,selection:i}; } } export class ModalFormData extends ActionFormData { textField(){return this;} async show(p){ const v=p.answers?.shift(); return v===undefined?{canceled:true}:{canceled:false,formValues:[v]}; } }' > $d/forms.js
echo 'export const data=(p)=>p.d; export const isAdmin=(p)=>!!p.admin; export const msg=(p,t)=>p.sendMessage(t); export const notify=msg; export const addGold=(p,n)=>{p.d.gold=Math.max(0,(p.d.gold??0)+Math.round(n));};' > $d/player.js
echo 'export const lineOf=(d)=>d?.cls;' > $d/classlock.js
echo 'export const P=[]; export const partyOf=(id)=>P.find((q)=>q.members.includes(id));' > $d/party.js
echo 'import { system } from "@minecraft/server"; export const casts=[]; export const FX=new Proxy({},{get:()=>()=>{}}); export function teleCircle(c,at,r,cast,color,on){ casts.push([at,r]); system.runTimeout(()=>{ if(c.boss.isValid) on(at); },cast); return at; }' > $d/bosses.js
echo 'export const rawDamage=(a)=>a;' > $d/boss2.js
mkdir -p $d/again; cp $d/*.js $d/package.json $d/again/
