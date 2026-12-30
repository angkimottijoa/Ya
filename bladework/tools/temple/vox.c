#include <stdio.h>
#include <stdlib.h>
/* Draws a grid of blocks: real block textures, sun with shadows, sky light, lamps, haze. Used only for looking at a building before it goes into the game. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef unsigned char u8; typedef unsigned short u16;
typedef struct {float x,y,z;} V;
static V v3(float a,float b,float c){V v={a,b,c};return v;}
static V add(V a,V b){return v3(a.x+b.x,a.y+b.y,a.z+b.z);} static V mul(V a,float s){return v3(a.x*s,a.y*s,a.z*s);} static V mm(V a,V b){return v3(a.x*b.x,a.y*b.y,a.z*b.z);}
static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static V nrm(V a){return mul(a,1.f/sqrtf(dot(a,a)));}
static V mix(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
static const u16*G; static int X,Y,Z; static const u8*TEX; static const int*INF; static const float*BOX; static u8*C8; static int cx,cy,cz; static float*LT; static V SUN,SUNC,SKYT,SKYH,GRD; static float HAZE;
/* INF per block: [kind 0 solid 1 cutout 2 glass 3 water, firstbox, nbox, texside, textop, glow, texend] ; BOX: 6 floats */
#define ID(x,y,z) G[((size_t)(x)*Y+(y))*Z+(z)]
typedef struct {float t; V n; int id; V p; float r,g,b,a;} Hit;
static int texel(int id,V p,V n,float*rgba){const int*f=INF+id*7; int t; float u,v;
  if(fabsf(n.y)>.5f){t=f[4];u=p.x;v=p.z;} else if(fabsf(n.x)>.5f){t=f[3];u=n.x<0?p.z:1-p.z;v=1-p.y;} else {t=f[3];u=n.z>0?p.x:1-p.x;v=1-p.y;}
  int a=(int)(u*16),b=(int)(v*16); a=a<0?0:a>15?15:a; b=b<0?0:b>15?15:b; const u8*q=TEX+(((size_t)t*16+b)*16+a)*4; for(int i=0;i<3;i++){float c=q[i]/255.f; rgba[i]=powf(c,2.2f);} rgba[3]=q[3]/255.f; return q[3]>100;}
static int trace(V o,V d,float tmin,float tmax,int glass,Hit*h){
  float inv[3]={1/(fabsf(d.x)<1e-7f?1e-7f:d.x),1/(fabsf(d.y)<1e-7f?1e-7f:d.y),1/(fabsf(d.z)<1e-7f?1e-7f:d.z)}, O[3]={o.x,o.y,o.z}, S[3]={X,Y,Z};
  float t0=tmin,t1=tmax; for(int i=0;i<3;i++){float a=(0-O[i])*inv[i],b=(S[i]-O[i])*inv[i]; if(a>b){float q=a;a=b;b=q;} if(a>t0)t0=a; if(b<t1)t1=b;} if(t0>=t1)return 0;
  float t=t0+1e-4f; int guard=0;
  while(t<t1&&guard++<2000){ float P[3]={o.x+d.x*t,o.y+d.y*t,o.z+d.z*t}; int c[3]; for(int i=0;i<3;i++){c[i]=(int)floorf(P[i]); if(c[i]<0||c[i]>=(int)S[i])return 0;}
    int big=!C8[((c[0]>>3)*cy+(c[1]>>3))*cz+(c[2]>>3)]; int id=big?0:ID(c[0],c[1],c[2]);
    if(id){const int*f=INF+id*7; if(f[0]<2||glass){ float bt=1e9f; V bn={0,0,0},bp={0,0,0}; float bc[4];
        for(int k=0;k<f[2];k++){const float*B=BOX+(f[1]+k)*6; float a0=-1e9f,a1=1e9f; int ax=0; for(int i=0;i<3;i++){float a=(c[i]+B[i]-O[i])*inv[i],b=(c[i]+B[i+3]-O[i])*inv[i]; if(a>b){float q=a;a=b;b=q;} if(a>a0){a0=a;ax=i;} if(b<a1)a1=b;}
          for(int side=0;side<2;side++){ float tt=side?a1:a0; if(side&&f[0]!=1)break; if(a0<=a1+1e-6f&&tt>tmin&&tt<bt&&tt<tmax){ int az=ax; if(side){az=0;float m=1e9f;for(int i=0;i<3;i++){float a=(c[i]+B[i]-O[i])*inv[i],b=(c[i]+B[i+3]-O[i])*inv[i];float mx=a>b?a:b;if(mx<m){m=mx;az=i;}}}
            V n={0,0,0}; float s=-1; if(az==0)n.x=d.x>0?s:-s; if(az==1)n.y=d.y>0?s:-s; if(az==2)n.z=d.z>0?s:-s; V p={o.x+d.x*tt-c[0],o.y+d.y*tt-c[1],o.z+d.z*tt-c[2]}; float q[4]; if(texel(id,p,n,q)){bt=tt;bn=n;bp=p;memcpy(bc,q,16);break;} } } }
        if(bt<1e8f){h->t=bt;h->n=bn;h->id=id;h->p=bp;h->r=bc[0];h->g=bc[1];h->b=bc[2];h->a=bc[3];return 1;} } }
    float te=1e9f; for(int i=0;i<3;i++){float lo,hi; if(big){lo=(c[i]>>3)*8;hi=lo+8;}else{lo=c[i];hi=lo+1;} float e=(inv[i]>0?hi:lo); e=(e-O[i])*inv[i]; if(e<te)te=e;}
    t=(te>t?te:t)+1e-4f*(1+t*.004f); }
  return 0;}
static V sky(V d){float y=d.y; V c=y>0?mix(SKYH,SKYT,powf(y,.45f)):mix(SKYH,GRD,powf(-y<1?-y:1,.5f)); float s=dot(d,SUN); if(s>0){c=add(c,mul(SUNC,.10f*powf(s,6)+.16f*powf(s,48)));} return c;}
static float lamp(V p){int a=(int)floorf(p.x),b=(int)floorf(p.y),c=(int)floorf(p.z); float s=0,w=0; float fx=p.x-a-.5f,fy=p.y-b-.5f,fz=p.z-c-.5f; int sx=fx<0?-1:1,sy=fy<0?-1:1,sz=fz<0?-1:1; fx=fabsf(fx);fy=fabsf(fy);fz=fabsf(fz);
  for(int i=0;i<8;i++){int x=a+(i&1?sx:0),y=b+(i&2?sy:0),z=c+(i&4?sz:0); if(x<0||y<0||z<0||x>=X||y>=Y||z>=Z)continue; float k=(i&1?fx:1-fx)*(i&2?fy:1-fy)*(i&4?fz:1-fz); float l=LT[((size_t)x*Y+y)*Z+z]; if(l<0)continue; s+=k*l;w+=k;} return w>.01f?s/w:0;}
static V LAMPC={1.f,.62f,.30f};
static float rnd(unsigned*s){*s^=*s<<13;*s^=*s>>17;*s^=*s<<5;return (*s&0xffffff)/16777216.f;}
static V shade(V o,V d,unsigned*sd,int ao){V col={0,0,0}; float tr=1; V tint={1,1,1}; float t0=0; 
  for(int k=0;k<6;k++){Hit h; if(!trace(o,d,t0,3000,1,&h)){col=add(col,mul(mm(sky(d),tint),tr));break;}
    int kind=INF[h.id*7],glow=INF[h.id*7+5]; V p=add(o,mul(d,h.t)),n=h.n; if(dot(n,d)>0)n=mul(n,-1); V q=add(p,mul(n,2e-3f)); V alb={h.r,h.g,h.b};
    float nl=dot(n,SUN); V L={0,0,0}; if(nl>0){Hit s; V jd=nrm(add(SUN,v3((rnd(sd)-.5f)*.012f,(rnd(sd)-.5f)*.012f,(rnd(sd)-.5f)*.012f))); if(!trace(q,jd,0,900,0,&s))L=mul(SUNC,nl);}
    V A={0,0,0}; for(int i=0;i<ao;i++){float u=rnd(sd)*6.2831853f,w=rnd(sd),r=sqrtf(w); V a=fabsf(n.y)>.5f?v3(1,0,0):v3(0,1,0); V b1=fabsf(n.y)>.5f?v3(0,0,1):(fabsf(n.x)>.5f?v3(0,0,1):v3(1,0,0)); V dd=nrm(add(add(mul(a,cosf(u)*r),mul(b1,sinf(u)*r)),mul(n,sqrtf(1-w)))); Hit s;
      if(trace(q,dd,0,28,0,&s)){V bc={s.r,s.g,s.b}; float sl=dot(s.n,SUN)>0?.30f:.10f; A=add(A,mul(bc,sl*(1-s.t/28*.3f)*.55f));} else {V sk=sky(dd); A=add(A,mm(sk,dd.y<0?v3(.55f,.55f,.55f):v3(1,1,1)));} }
    if(ao)A=mul(A,1.f/ao); float l=lamp(add(p,mul(n,.5f)))/15.f; l=l*l*1.5f; V lit=add(add(L,A),add(v3(.020f,.021f,.026f),mul(LAMPC,l))); if(glow){float e=glow==13?1.7f:glow<9&&glow>5&&INF[h.id*7]==2||glow==4?glow*.085f:glow<9?1.1f:glow*.22f; lit=v3(e,e*.90f,e*.75f);}
    V c=mm(alb,lit); float fog=1-expf(-h.t*HAZE); c=mix(c,sky(nrm(v3(d.x,d.y*.35f+.03f,d.z))),fog);
    if(kind>=2){float a=kind==3?.72f:.5f; col=add(col,mul(mm(c,tint),tr*a)); tr*=1-a; tint=mm(tint,add(v3(.35f,.35f,.35f),mul(alb,1.1f))); t0=h.t+.02f; continue;}
    col=add(col,mul(mm(c,tint),tr)); break;} return col;}
void lampgrid(const u16*g,int x,int y,int z,const int*inf,float*lt){size_t n=(size_t)x*y*z; int*q=malloc(n*sizeof(int)); size_t a=0,b=0; for(size_t i=0;i<n;i++){int id=g[i]; int gl=id?inf[id*7+5]:0; int solid=id&&inf[id*7]==0&&inf[id*7+6]; lt[i]=gl?gl:solid?-1:0; if(gl)q[b++]=i;}
  while(a<b){size_t i=q[a++]; float l=lt[i]; if(l<=1)continue; int zc=i%z,yc=i/z%y,xc=i/z/y; int D[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}}; for(int k=0;k<6;k++){int u=xc+D[k][0],v=yc+D[k][1],w=zc+D[k][2]; if(u<0||v<0||w<0||u>=x||v>=y||w>=z)continue; size_t j=((size_t)u*y+v)*z+w; if(lt[j]>=0&&lt[j]<l-1){lt[j]=l-1; if(b<n)q[b++]=j;}}} free(q);}
void render(const u16*g,int x,int y,int z,const u8*tex,const int*inf,const float*box,float*lt,const float*cam,const float*env,int W,int H,int spp,int ao,float*out){
  G=g;X=x;Y=y;Z=z;TEX=tex;INF=inf;BOX=box;LT=lt; cx=(x+7)/8;cy=(y+7)/8;cz=(z+7)/8; C8=calloc((size_t)cx*cy*cz,1); for(int i=0;i<x;i++)for(int j=0;j<y;j++)for(int k=0;k<z;k++)if(ID(i,j,k))C8[((i>>3)*cy+(j>>3))*cz+(k>>3)]=1;
  SUN=nrm(v3(env[0],env[1],env[2]));SUNC=v3(env[3],env[4],env[5]);SKYT=v3(env[6],env[7],env[8]);SKYH=v3(env[9],env[10],env[11]);GRD=v3(env[12],env[13],env[14]);HAZE=env[15]; {const char*e=getenv("LAMP"); if(e)sscanf(e,"%f,%f,%f",&LAMPC.x,&LAMPC.y,&LAMPC.z);}
  V o=v3(cam[0],cam[1],cam[2]),f=nrm(v3(cam[3]-cam[0],cam[4]-cam[1],cam[5]-cam[2])),r=nrm(v3(-f.z,0,f.x)),u=v3(r.y*f.z-r.z*f.y,r.z*f.x-r.x*f.z,r.x*f.y-r.y*f.x); float k=tanf(cam[6]*.00872665f);
  #pragma omp parallel for schedule(dynamic,4)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){unsigned sd=(j*7919u+i*104729u+1)*2654435761u|1; V s={0,0,0}; for(int a=0;a<spp;a++){float px=(i+rnd(&sd)-W*.5f)/(H*.5f)*k,py=-(j+rnd(&sd)-H*.5f)/(H*.5f)*k; V c=shade(o,nrm(add(f,add(mul(r,px),mul(u,py)))),&sd,ao); float m=fmaxf(c.x,fmaxf(c.y,c.z)); if(m>4)c=mul(c,4/m); s=add(s,c);} float*q=out+((size_t)j*W+i)*3; q[0]=s.x/spp;q[1]=s.y/spp;q[2]=s.z/spp;}
  free(C8);}
