"""Shibuya Stream survey, step export; run in one folder with bldg_53393586.gml, b.gml (the building cut out of it) and its texture images"""
"""survey -> mc/stream_survey.json: outline heights and what every metre of the four tower fronts is"""
import numpy as np,json
S='./'; g=np.load(S+'grid.npz'); out={}
R=np.random.default_rng(4); st=[41,48,54,58,62,65,68,72,76,82,86,90,94,98,103,107,111,115,120,124,128,132,137,141,145,150,154,158,162,166,171,176,182]
PB={'back_pv':{48:[(1,1),(9,1),(16,2),(23,1),(30,2),(38,1),(44,2),(53,1),(60,1),(67,2),(73,2)],41:[(0,2),(8,2),(15,1),(23,2),(31,2),(39,2),(45,2),(50,2),(59,2),(68,2),(74,1)]},'side_pu':{48:[(1,1),(8,2),(16,2),(24,2),(33,2),(39,1)],41:[(1,2),(9,2),(18,1),(23,2),(32,2),(39,1)]}}
for n in g.files:
    a=g[n].copy(); c=np.where((a[100]!='.'))[0]; a=a[:,c[0]:c[-1]+1]; W=a.shape[1]; shade=n in('front_mv','side_mu'); prev=None
    for y0,y1 in zip(st[:-1],st[1:]):
        r=a[y0+(y1-y0)//2-1]; pan=[]; i=0
        while i<W:
            if r[i]=='P':
                j=i
                while j<W and r[j]=='P': j+=1
                pan.append((i,j-i)); i=j
            else: i+=1
        gr=[k for k in range(W) if r[k]=='G']
        if shade: pan=[(p,w) for p,w in pan if w<=2 or (w==3 and y0>76 and y0<171)]
        if shade and y0>=171: pan=[(p,2 if i%2 else 1) for i,p in enumerate([3,11,23,32,43,52,66,73] if n=='front_mv' else [3,11,20,29,37])]
        if prev is not None and shade:                                                              # reflections hid some panels: carry on from the storey above
            for p,w in prev:
                if all(abs(p-q)>4 for q,_ in pan) : pan.append((min(max(p+int(R.integers(-1,2)),0),W-w),w))
            pan.sort()
        o=[]; 
        for p,w in sorted(pan):
            if o and p<=o[-1][0]+o[-1][1]: continue
            o.append((p,min(w,3)))
        pan=o; prev=[(p,w) for p,w in o if w<=3]
        a[y0:y1]='B' if 0 else 'W'; 
        if y1<=54: a[y0:y1]='O'
        elif y0<171: a[y1-1]='B'
        if y1<=54:                                                                                    # planted strips stand beside the panels
            if shade: gr=[p+w for i,(p,w) in enumerate(pan) if i%4!=3]; gr=gr+[k+1 for k in gr]
            lab=[]; 
            for k in gr: lab.append(k)
            runs=[]; 
            for k in sorted(lab):
                if runs and k==runs[-1][-1]+1 and len(runs[-1])<2: runs[-1].append(k)
                elif not runs or k>runs[-1][-1]+2: runs.append([k])
            if n in('back_pv','side_pu'): pan=PB[n][y0]
            for q in runs:
                for k in q:
                    if k<W: a[y0:y1,k]='G'
        for p,w in pan: a[y0:y1,p:p+w]='P'
    out[n]=[''.join(r) for r in a[41:182]]; print(n,W)
h=np.load(S+'h.npy'); m=(h>=166); print('tower',np.argwhere(m).min(0),np.argwhere(m).max(0)); json.dump(dict(source='PLATEAU Shibuya-ku 2025, MLIT Japan, CC BY 4.0',fronts=out,height=h.astype(int).tolist()),open('stream_survey.json','w'),separators=(',',':'))
