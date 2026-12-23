import json,sys,os
def load(r):
    D={}
    for f in ('rpg_form','rpg_forge'):
        p=f'{r}/ui/{f}.json'
        if os.path.exists(p):
            for k,v in json.load(open(p)).items(): D[f+'.'+k.split('@')[0]]=(v,k.split('@')[1] if '@' in k else None)
    return D
def res(D,v,base,seen=0):
    v=dict(v) if isinstance(v,dict) else {}
    while base in D and seen<12: b,n=D[base]; v={**b,**v} if isinstance(b,dict) else v; base=n; seen+=1
    return v
def count(D,v,base,N,dep=0):
    v=res(D,v,base); c=1; b=len(v.get('bindings',[]) or []); ops=sum(x.get('source_property_name','').count(' - ') for x in v.get('bindings',[]) or [] if isinstance(x,dict))
    vars={k:x for k,x in v.items() if k.startswith('$')}
    kids=[]
    for ch in v.get('controls',[]) or []:
        for k,x in ch.items(): kids.append((x,k.split('@')[1] if '@' in k else None,1))
    if '$scrolling_content' in v: kids.append(({},v['$scrolling_content'],1))
    fa=v.get('factory')
    if fa: kids.append(({},fa.get('control_ids',{}).get('button',fa.get('control_name','')).lstrip('@'),N))
    if v.get('type')=='grid' and 'grid_item_template' in v: g=v.get('grid_dimensions',[1,1]); kids.append(({},v['grid_item_template'],g[0]*g[1]))
    if dep<30:
        for x,b0,m in kids:
            if isinstance(b0,str) and b0.startswith('$'): b0=None
            q=count(D,x,b0,N,dep+1); c+=q[0]*m; b+=q[1]*m; ops+=q[2]*m
    return c,b,ops
for r in sys.argv[1:]: D=load(r); print(r,'controls, bindings, string sums for 25 lines:',count(D,{},'rpg_form.router',25), 'json KB', sum(os.path.getsize(f'{r}/ui/{f}.json') for f in('rpg_form','rpg_forge') if os.path.exists(f'{r}/ui/{f}.json'))//1024)
