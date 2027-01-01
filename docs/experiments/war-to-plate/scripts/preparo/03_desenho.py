"""Freezes the numbers the test needs, using only prices up to February 2026: the noise, the 95% limits, the leak of national price moves, the pooled result of 2013-2026, and the odds of each answer.
Every false date puts the exposure of 2026 (hauls and the diesel rise of each state) on the prices of another year. Writes scripts/teste-final/projeto.json and dados/final-tabelas/desenho.txt"""
import json,sys
from math import erf
from pathlib import Path
import numpy as np
W=Path.home()/'Downloads/tokens4humanity/guerra-ao-prato';sys.path.insert(0,str(W/'scripts/teste-final'));import teste as T
out=[]
def say(*a):s=' '.join(str(x) for x in a);print(s);out.append(s)
t=T.Tables();assert t.mo[-1]=='202602';raw=T.table;memo={}
def table(t_,last,**k):
    key=(last,tuple((a,tuple(sorted(v.items())) if isinstance(v,dict) else tuple(v) if isinstance(v,(list,tuple)) else v) for a,v in sorted(k.items())))
    if key not in memo:memo[key]=raw(t_,last,**k)
    return memo[key]
T.table=table
PRE=['202512','202601','202602'];war,nat=t.rise(PRE,['202604','202605','202606']);war2,nat2=t.rise(PRE,['202609','202610','202611']);sd=lambda b:b.std(ddof=1)
def dates(a,b):
    o=[a]
    while o[-1]<b:o.append(T.add(o[-1],1))
    return o
def noise(name,L,rise,n,**k):
    b=np.array([T.solve(table(t,l,rise=rise,**k))[0] for l in L]);q=np.array([abs(t.rise(*T.windows(l,k.get('gap',1)))[1])<=.35 for l in L]);w=np.array([l>='201703' for l in L]);f=np.array([l[4:]=='02' for l in L]);S=[sd(b),sd(b[q]),sd(b[q&w]),sd(b[f])]
    say(f"{name}: spread in cents, all {len(L)} dates {100*n*S[0]:.2f}, {q.sum()} quiet dates {100*n*S[1]:.2f}, {(q&w).sum()} quiet since March 2017 {100*n*S[2]:.2f}, {f.sum()} Februaries {100*n*S[3]:.2f}; mean of quiet dates {100*n*b[q].mean():+.2f}; 95% of all dates are below {100*n*np.quantile(b,.95):.1f}")
    return b,q,w,dict(noise=round(float(max(S)),5),q95=round(float(np.quantile(b,.95)),5),past=[round(float(x),5) for x in b])
say(f'diesel, December-February to April-June 2026: Brazil {nat:+.3f} R$/l, states {min(war.values()):.2f} to {max(war.values()):.2f}; to September-November {nat2:+.3f}');say('by state',{k:round(float(v),2) for k,v in sorted(war.items(),key=lambda z:z[1])})
L=dates('201303','202510');P={'national_rise':round(float(nat),5)};b,q,w,P['main']=noise('MAIN',L,war,nat);_,_,_,P['conab']=noise('the same without salt (stand-in for the second survey)',L,war,nat,skip=('salt',));noise('the same without sugar',L,war,nat,skip=('sugar refined','sugar crystal'));noise('the same, salt by sea',L,war,nat,sea=True)
_,_,_,P['late']=noise('LATER MONTHS',dates('201303','202505'),war2,nat2,gap=6);_,_,_,P['dear']=noise('dear foods',L,war,nat,foods=T.DEAR)
al=lambda x,k:np.corrcoef(x[:-k],x[k:])[0,1];r=[max(al(b,k),0) for k in range(1,7)];say('neighbouring dates share months: correlation',[round(float(x),2) for x in r],'so',len(L),'dates are worth about',round(len(L)/(1+2*sum((1-k/len(L))*v for k,v in enumerate(r,1)))))
# leak: what a national move of a food does to the distance slope, R$/kg per 1,000 km. Same windows, pooled over all dates, error by calendar year
n=d=0;A=[]
def within(R):
    f=np.unique([z[0] for z in R],return_inverse=True)[1];u=np.unique([z[1] for z in R],return_inverse=True)[1];y,x,k=np.array([z[2:] for z in R]).T;m=np.array([y[f==i].mean() for i in range(f.max()+1)])[f]
    v=1/(np.array([y[f==i].var() for i in range(f.max()+1)])[f]+.0005);s=np.sqrt(v/v.mean());E=np.c_[np.eye(f.max()+1)[f],np.eye(u.max()+1)[u][:,1:]]*s[:,None];Q=np.linalg.qr(E)[0];g=lambda a:a*s-Q@(Q.T@(a*s));return g(m*k),g(y)
for l in L:g,y=within(table(t,l,rise=war));A.append((l[:4],g@y,g@g))
lk=sum(a[1] for a in A)/sum(a[2] for a in A);z={}
for c,xy,xx in A:z[c]=z.get(c,0)+xy-lk*xx
z=np.array(list(z.values()));say(f"LEAK of national moves: {lk:+.3f} R$/kg per 1,000 km (error by year {np.sqrt((z**2).sum()*len(z)/(len(z)-1))/sum(a[2] for a in A):.3f})");P['leak']=round(float(lk),4)
# every real diesel move before the war, at several delays. Placebo: the same with the diesel series shifted by 12 to 145 months
S0={u:dict(v) for u,v in t.st.items()};B0=dict(t.br);M=dates('201301','202602')
def shifted(h):
    for u,v in [*S0.items(),('BR',B0)]:
        x=np.array([v.get(m,np.nan) for m in M]);k=np.isnan(x);x[k]=np.interp(np.flatnonzero(k),np.flatnonzero(~k),x[~k]);y=x[0]+np.r_[0,np.cumsum(np.roll(np.diff(x),h))];(t.br if u=='BR' else t.st[u]).update(zip(M,y))
def pool(D,gap):
    T.table=raw;r=T.pooled(t,D,gap);T.table=table;return r
say('EVERY REAL DIESEL MOVE BEFORE THE WAR, litres per kilo per 1,000 km (truck, one way: 30 t 0.0167, 14 t 0.0238)')
for gap in(1,3,6,9):
    D=dates('201303',T.add('202602',-gap-3));e,s=pool(D,gap);x=[]
    for h in range(12,146,9 if gap!=6 else 3):shifted(h);x.append(pool(D[::3],gap)[0])
    t.st={u:dict(v) for u,v in S0.items()};t.br=dict(B0);err=max(s,np.std(x));say(f"  {gap+3} months between the middles of the two windows: {e:+.4f}, error by year {s:.4f}, spread with shifted diesel {np.std(x):.4f}, 5% one-sided range {e-T.Z*err:+.4f} to {e+T.Z*err:+.4f}")
    if gap==6:P['pooled']=dict(estimate=round(float(e),5),error=round(float(err),5))
json.dump(P,open(T.J,'w'));T.P=P
say('FROZEN, in cents: upper limit = estimate +',round(100*nat*P['main']['noise']*T.Z,2),'| lower limit = estimate -',round(100*nat*P['main']['q95'],2),'| later months',round(100*nat2*P['late']['noise']*T.Z,2),round(100*nat2*P['late']['q95'],2),'| second survey',round(100*nat*P['conab']['noise']*T.Z,2),round(100*nat*P['conab']['q95'],2))
say('\nODDS OF EACH ANSWER: the whole rule with its checks, on the dates before the war, by size of an invented effect')
for nm,sel in((f'all {len(L)} dates',np.ones(len(L),bool)),(f'{(q&w).sum()} quiet since March 2017',q&w)):
    for s in(0,.0137/1.15,.0191/1.15,.0238,.0476,.08/1.15):
        o=[T.judge(t,l,rise=war,nat=nat,inject=s,show=False) for l,k in zip(L,sel) if k];a=[x[0] for x in o];g=lambda f:f'{sum(bool(f(x)) for x in a)/len(a):.0%}'
        say(f"  {nm:27s} true {100*nat*s:4.1f}: arrived {g(lambda x:'ARRIVED' in x)} (of these, more than the fuel explains {g(lambda x:'more than' in x)}) | dearer but a check failed {g(lambda x:'check failed' in x)} | far places cheaper {g(lambda x:'cheaper' in x)} | cannot tell {g(lambda x:x=='WE CANNOT TELL')} | cannot tell, less than the round trip {g(lambda x:'less than' in x)}")
o=[(l,T.judge(t,l,rise=war,nat=nat,show=False)) for l in L];say('false alarms when nothing was added:',[(l,round(100*nat*x[1],1),x[0][:14]) for l,x in o if x[3]>0]);e=[x[1]-.0476+max(P['main']['noise'],x[2])*T.Z for _,x in o]
fails={}
for l in L:
    x=T.judge(t,l,rise=war,nat=nat,inject=.0476,show=False)
    if x[3]>0:
        for k,v in x[5].items():fails[k]=fails.get(k,0)+(not v)
say('checks that stopped a true round-trip effect, number of dates:',fails)
say('separate dates, 7 months apart, alarms by starting month:',[int(sum(o[i][1][3]>0 for i in range(s,len(L),7))) for s in range(7)],'of',len(L[::7]))
(W/'dados/final-tabelas/desenho.txt').write_text('\n'.join(out)+'\n')
