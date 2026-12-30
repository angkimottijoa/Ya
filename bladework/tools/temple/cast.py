"""The hollow of a den as a solid cast, the way ant nests are cast in metal: shows how its burrows run. usage: S=<dir>/ cast.py (reads warren.npz, writes cast.npz)"""
import numpy as np
import os; S=os.environ["S"]+"/"; d=np.load(S+"warren.npz"); n=[str(v) for v in d["names"]]; g=d["grid"]
solid=np.isin(g,[i for i,v in enumerate(n) if v in("packed_mud","dirt","coarse_dirt","tuff","rooted_dirt","air")==False]); rock=np.isin(g,[i for i,v in enumerate(n) if v in("packed_mud","dirt","coarse_dirt","tuff","rooted_dirt","gravel")]); a=~rock
o=np.zeros(g.shape,np.uint16); names=["air","packed_mud","stone_bricks","gold_block","terracotta","brown_terracotta"]; X,Y,Z=np.ogrid[:g.shape[0],:g.shape[1],:g.shape[2]]
o[a]=1; o[a&(Y>94)]=4; o[a&(Y<50)]=5; o[a&(np.abs(X-180)<25)&(Z>49)&(Z<139)&(Y>54)&(Y<97)]=2; o[a&(np.hypot(np.hypot(X-116,Z-118),(Y-13)*.9)<42)]=3; o[:3]=0; o[-3:]=0; o[:,:3]=0; o[:,-2:]=0; o[:,:,:3]=0; o[:,:,-3:]=0
np.savez_compressed(S+"cast.npz",names=np.array(names),grid=o)