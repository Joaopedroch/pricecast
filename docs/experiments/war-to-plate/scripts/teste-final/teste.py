"""THE FROZEN TEST of plano-final.md. Reads only the tables made by scripts/preparo (dados/final-tabelas).
Question: from December-February to April-June 2026, did food that travels farther by road get dearer than food that travels less, by the cost of the diesel?
  python -I teste.py            dry run on dates before the war (no price after February 2026 is opened)
  python -I teste.py GUERRA     the real run, once. Works only if the plan, this code and every input match their hashes, and only if no result exists yet.
Unit inside: litres of diesel per kilo per 1,000 road-km that reach the shop price. Printed: cents of a real per kilo per 1,000 km at the national diesel rise."""
import csv,hashlib,json,sys
from math import erf
from pathlib import Path
import numpy as np
W=Path.home()/'Downloads/tokens4humanity/guerra-ao-prato';O=W/'dados/final-tabelas'
FOODS=['salt','rice','sugar refined','sugar crystal','soy oil','UHT milk','chicken whole','chicken parts','pork'];DEAR=['coffee','beef topside','beef chuck','milk powder'];COLD=('chicken whole','chicken parts','pork')
CONAB={'rice':'rice','sugar crystal':'sugar crystal','sugar refined':'sugar refined','soy oil':'soy oil','UHT milk':'UHT milk','chicken whole':'chicken whole','chicken breast':'chicken parts','chicken legs':'chicken parts','pork chop':'pork','pork ribs':'pork','salt':'salt'}
UF27={'11':'RO','12':'AC','13':'AM','14':'RR','15':'PA','16':'AP','17':'TO','21':'MA','22':'PI','23':'CE','24':'RN','25':'PB','26':'PE','27':'AL','28':'SE','29':'BA','31':'MG','32':'ES','33':'RJ','35':'SP','41':'PR','42':'SC','43':'RS','50':'MS','51':'MT','52':'GO','53':'DF'}
SEA={'ES':.30,'RJ':.30,'SP':.40,'PR':.40,'SC':.40,'RS':.40,'MG':.75,'GO':1.30,'DF':1.40,'MS':1.40,'MT':2.00}     # salt by coastal ship to the nearest port, then this many 1,000 km by truck
Z=1.645                                                                                                             # one-sided 5%
BIG,ONE,TWO=.0167,.0238,.0476                                                                                       # litres per kilo per 1,000 km: 30 t truck one way; 14 t truck one way; 14 t truck with an empty return
J=Path(__file__).parent/'projeto.json';P=json.load(open(J)) if J.exists() else {}                                   # frozen numbers from scripts/preparo/03_desenho.py: noise, 95% limits, leak, estimates on past dates
rd=lambda n:list(csv.DictReader(open(O/n)))
add=lambda m,k:(lambda y:f'{y//12}{y%12+1:02}')(int(m[:4])*12+int(m[4:])-1+k)
def windows(last,gap=1,post=3):return [add(last,-k) for k in (2,1,0)],[add(last,gap+1+k) for k in range(post)]
class Tables:
    def __init__(s,war=False):
        s.br={r['month']:float(r['brl_litre']) for r in rd('diesel_brasil.csv')};s.st={}
        for r in rd('diesel_estados.csv'):s.st.setdefault(r['uf'],{})[r['month']]=float(r['brl_litre'])
        s.flow={}
        for r in rd('fluxos.csv'):s.flow.setdefault((r['food'],r['to']),[]).append((r['from'],float(r['share']),float(r['km'])/1000))
        s.base={(r['food'],r['uf']):float(r['brl_kg']) for r in rd('preco_base.csv')};R=rd('ipca_antes.csv')+(rd('depois_ipca.csv') if war else [])
        V={(r['food'],r['uf'],r['month']):float(r['pct']) for r in R};s.mo=sorted({k[2] for k in V});s.reg=sorted({k[1] for k in V});assert war or s.mo[-1]=='202602'
        s.i={}                                                                                                      # cumulated log index of each food in each region; a missing month stays missing
        for f in FOODS+DEAR:
            for u in s.reg:
                v=np.array([np.log1p(V.get((f,u,m),np.nan)/100) for m in s.mo]);ok=np.isfinite(v)
                if ok.sum()>24:a=int(np.argmax(ok));q=np.full(len(v),np.nan);q[a:]=np.where(ok[a:],np.nancumsum(v[a:]),np.nan);s.i[f,u]=dict(zip(s.mo,q))
        s.c={}
        for r in rd('loja_antes.csv')+(rd('depois_loja.csv') if war else []):s.c.setdefault((r['item'],r['ibge']),{})[r['month']]=np.log(float(r['brl_kg']))
    def rise(s,pre,post):                                                                                           # diesel, R$ a litre, by state and for Brazil
        g=lambda d:np.mean([d[m] for m in post if m in d])-np.mean([d[m] for m in pre if m in d]);return {u:g(d) for u,d in s.st.items()},g(s.br)
    def km(s,f,u,sea=False):return SEA[u] if sea and f=='salt' and u in SEA else sum(h*k for _,h,k in s.flow[f,u])
    def cost(s,f,u,rise,sea=False):                                                                                 # 1,000 km x R$ a litre: each stretch at the mean rise of the state it leaves and the state it reaches
        return SEA[u]*rise[u] if sea and f=='salt' and u in SEA else sum(h*k*(rise[o]+rise[u])/2 for o,h,k in s.flow[f,u])
def change(g,pre,post):
    a=[g[m] for m in pre if np.isfinite(g.get(m,np.nan))];b=[g[m] for m in post if np.isfinite(g.get(m,np.nan))];return np.mean(b)-np.mean(a) if len(a)>=2 and len(b)>=2 else np.nan
def table(t,last,foods=FOODS,gap=1,post=3,rise=None,sea=False,skip=(),out=None,survey='ibge'):
    """one row per food and place: log price change, fuel exposure / price before, km / price before"""
    pre,aft=windows(last,gap,post);rise=rise or t.rise(pre,aft)[0];R=[]
    if survey=='ibge':
        for f in foods:
            if f in skip:continue
            n=[np.nanmean([v.get(m,np.nan) for m in pre])-np.mean([v['202601'],v['202602']]) for (a,_),v in t.i.items() if a==f and any(np.isfinite(v.get(m,np.nan)) for m in pre) and np.isfinite(v['202601']+v['202602'])]
            g=np.exp(np.mean(n));p=lambda u:t.base[f,u]*g                                                            # price before, R$/kg: January-February 2026 level moved to the date by IBGE's own index
            R+=[(f,u,change(v,pre,aft),t.cost(f,u,rise,sea)/p(u),t.km(f,u,sea)/p(u)) for (a,u),v in t.i.items() if a==f and u!=out]
    else:
        for i in {k[0] for k in t.c}:
            p=[np.exp(np.mean([v[m] for m in pre if m in v])) for (a,_),v in t.c.items() if a==i and any(m in v for m in pre)]
            if p:p=np.median(p);R+=[(i,UF27[c[:2]],change(v,pre,aft),t.cost(CONAB[i],UF27[c[:2]],rise)/p,t.km(CONAB[i],UF27[c[:2]])/p) for (a,c),v in t.c.items() if a==i]
    R=[r for r in R if np.isfinite(r[2])]
    for _ in range(8):                                                                                              # five places per food, three foods per place
        nf={};nu={}
        for r in R:nf[r[0]]=nf.get(r[0],0)+1
        R=[r for r in R if nf[r[0]]>=5]
        for r in R:nu[r[1]]=nu.get(r[1],0)+1
        R=[r for r in R if nu[r[1]]>=3]
    return sorted(R)
def solve(R,leak=0.,inject=0.,full=False):
    """weighted least squares with one effect per food and one per place. Returns estimate and clustered error (largest of place, food and both)"""
    f=np.unique([r[0] for r in R],return_inverse=True)[1];u=np.unique([r[1] for r in R],return_inverse=True)[1];y,x,k=np.array([r[2:] for r in R]).T
    y=y+inject*x
    if leak:y=y-leak*np.array([y[f==i].mean() for i in range(f.max()+1)])[f]*k                                      # takes out what a national price move does to the slope
    med=lambda a,g:np.array([np.median(a[g==i]) for i in range(g.max()+1)])[g]
    r=y-med(y,f);r=r-med(r,u);s=5*1.4826*med(abs(r),f)+1e-12;y=y-r+np.clip(r,-s,s)                                   # outliers pulled back to five robust deviations of the food
    w=1/(np.array([y[f==i].var() for i in range(f.max()+1)])[f]+.0005);q=np.sqrt(w/w.mean())
    E=np.c_[np.eye(f.max()+1)[f],np.eye(u.max()+1)[u][:,1:]]*q[:,None];Q=np.linalg.qr(E)[0];res=lambda a:a-Q@(Q.T@a);X=res(x*q);Y=res(y*q);S=X@X;b=X@Y/S;e=Y-b*X
    cl=lambda g:(np.bincount(g,X*e)**2).sum()/S**2*(g.max()+1)/g.max();se=np.sqrt(max(cl(u),cl(f),cl(u)+cl(f)-((X*e)**2).sum()/S**2))
    return (b,se,R,X**2/S) if full else (b,se)
def limits(b,se,name,scale=1.):
    """lower: the estimate must beat 95% of the past dates. upper: never below what an estimate of zero would give, so luck cannot make it small"""
    n=P[name];return b-max(n['q95']*scale,Z*se),b+max(n['noise']*scale,se)*Z,max(b,0)+max(n['noise']*scale,se)*Z
def judge(t,last,rise=None,nat=None,inject=0.,gap=1,post=3,show=True):
    """the whole decision. No choice is left here."""
    pre,aft=windows(last,gap,post);st,br=t.rise(pre,aft);rise=rise or st;nat=nat or br;k=P['national_rise']/abs(nat);K=dict(gap=gap,post=post,rise=rise);s_=lambda **a:solve(table(t,last,**{**K,**a}),inject=inject)
    b,se,R,h=solve(table(t,last,**K),inject=inject,full=True);lo,up,X=limits(b,se,'main',k)
    A={'without salt':s_(skip=('salt',))[0],'without both sugars':s_(skip=('sugar refined','sugar crystal'))[0],'without rice':s_(skip=('rice',))[0],'without soybean oil':s_(skip=('soy oil',))[0],'salt by sea south of Bahia':s_(sea=True)[0]}
    G={u:s_(out=u)[0] for u in t.reg};c0,cs=solve(table(t,last,**K),leak=P['leak'],inject=inject);cl=limits(c0,cs,'main',k)[0];dl=limits(*solve(table(t,last,foods=DEAR,**K)),'dear',k)[0];one,two=ONE*nat,TWO*nat
    ok={**{n:v>0 for n,v in A.items()},'without each region':min(G.values())>0,'dear foods quiet':dl<=0,'national moves removed':cl>0}
    if up<0:a='WE CANNOT TELL: far places got cheaper'
    elif lo>0 and all(ok.values()):a='IT ARRIVED'+(', and more than the fuel explains' if lo>TWO else '')
    elif lo>0:a='WE CANNOT TELL: far places got dearer, but a check failed'
    else:a='WE CANNOT TELL'+(': less than the full round trip arrived' if X<TWO else '')
    if show:
        c=lambda v:f'{100*nat*v:+.1f}';past=np.array(P['main']['past'])*k;say(f"{pre[0]}-{pre[-1]} to {aft[0]}-{aft[-1]} | diesel {nat:+.2f} | fuel, cents per kilo per 1,000 km: 30 t one way {100*BIG*nat:.1f}, 14 t one way {100*one:.1f}, 14 t round trip {100*two:.1f}")
        say(f"  range {c(lo)} to {c(up)} (centre {c(b)}, clustered error {100*nat*se:.1f}) | X, the upper limit to publish {c(X)} | {int((past>=b).sum())} of {len(past)} past dates gave as much | rows {len(R)}");say('  sign checks',{n:c(v) for n,v in A.items()},'| one region out',c(min(G.values())),'to',c(max(G.values())),'| dear foods, lower limit',c(dl),'| national moves removed: centre',c(c0),'lower limit',c(cl));say('  failed:',[n for n,v in ok.items() if not v] or 'none')
        for i,n in((0,'food'),(1,'region')):
            g={};[g.__setitem__(r[i],g.get(r[i],0)+v) for r,v in zip(R,h)];say(f'  weight by {n}',{m:f'{v:.0%}' for m,v in sorted(g.items(),key=lambda z:-z[1])[:6]})
        say('  ANSWER:',a)
    return a,b,se,lo,X,ok
def second(t,last,survey,gap,name,key):
    pre,aft=windows(last,gap,3);rise,nat=t.rise(pre,aft);R=table(t,last,gap=gap,rise=rise,survey=survey);b,se=solve(R);lo,up,X=limits(b,se,key);past=np.array(P[key]['past']);p=(1+(past>=b).sum())/(1+len(past));c=lambda v:f'{100*nat*v:+.1f}'
    say(f"{name}: {pre[0]}-{pre[-1]} to {aft[0]}-{aft[-1]} | diesel {nat:+.2f} | rows {len(R)} | range {c(lo)} to {c(up)} cents (centre {c(b)}) | X {c(X)} | fuel: 14 t one way {100*nat*ONE:.1f}, round trip {100*nat*TWO:.1f}");return p
def pooled(t,dates,gap):
    """every real diesel move, one number: litres per kilo per 1,000 km. Error: the larger of the error by calendar year and the frozen spread under shifted diesel"""
    n=d=0;A=[]
    for l in dates:
        R=table(t,l,gap=gap);f=np.unique([r[0] for r in R],return_inverse=True)[1];u=np.unique([r[1] for r in R],return_inverse=True)[1];y,x=np.array([r[2:4] for r in R]).T;v=1/(np.array([y[f==i].var() for i in range(f.max()+1)])[f]+.0005);s=np.sqrt(v/v.mean())
        E=np.c_[np.eye(f.max()+1)[f],np.eye(u.max()+1)[u][:,1:]]*s[:,None];Q=np.linalg.qr(E)[0];g=lambda a:a*s-Q@(Q.T@(a*s));x,y=g(x),g(y);n+=x@y;d+=x@x;A.append((l[:4],x@y,x@x))
    b=n/d;z={}
    for c,xy,xx in A:z[c]=z.get(c,0)+xy-b*xx
    z=np.array(list(z.values()));return b,np.sqrt((z**2).sum()*len(z)/(len(z)-1))/d
def sizes(t,last='202602',war=False):
    """how big: fuel in one kilo against the price move of the same months. A description, not a test"""
    pre,aft=windows(last);nat=t.rise(pre,aft)[1];pop={r['uf']:float(r['share']) for r in rd('populacao.csv')}
    for f in FOODS:
        km={u:t.km(f,u) for u in pop};m=sum(pop[u]*km[u] for u in pop);p=sum(pop[u]*t.base[f,u] for u in pop);far=max(t.reg,key=km.get);h=(.0250,.0694) if f in COLD else (BIG,TWO);s=f"  {f:14s} R$ {p:5.2f} | mean haul {1000*m:5.0f} km: {100*nat*h[0]*m:4.1f} to {100*nat*h[1]*m:4.1f} cents (high end {nat*h[1]*m/p:.1%} of the price) | longest {far} {1000*km[far]:.0f} km: {100*nat*h[0]*km[far]:4.1f} to {100*nat*h[1]*km[far]:4.1f}"
        if war:y=np.mean([v for v in (change(g,pre,aft) for (a,u),g in t.i.items() if a==f) if np.isfinite(v)]);s+=f" | shop price moved {100*p*(np.exp(y)-1):+.0f} cents ({np.exp(y)-1:+.1%})"
        say(s)
LOG=[]
def say(*a):s=' '.join(str(x) for x in a);print(s);LOG.append(s)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def check_hashes():
    plan=(W/'plano-final.md').read_text();q=(W/'plano-final.sha256').read_text().split();assert q[0]==sha(W/'plano-final.md'),'the plan changed after it was frozen'
    for f in(Path(__file__),J,*sorted((W/'scripts/preparo').glob('0*'))):assert sha(f) in plan,f'{f.name} is not the file named in the plan'
    n=0
    for l in (W/'dados/SHA256SUMS').read_text().splitlines():h,f=l.split(None,1);assert sha(W/'dados'/f.strip())==h,f;n+=1
    assert sha(W/'dados/SHA256SUMS') in plan;say('plan, code and',n,'files match their hashes. Plan frozen at',q[-1])
if __name__=='__main__':
    if sys.argv[1:]==['GUERRA']:
        out=W/'dados/resultado-guerra.txt';assert not out.exists(),'the real run was already made: read '+str(out);check_hashes();t=Tables(True);say('\nMAIN TEST');judge(t,'202602');say('\nSECOND TESTS (they cannot change the answer)')
        p={'later months':second(t,'202602','ibge',6,'later months, IBGE','late'),'second survey':second(t,'202602','conab',1,'second survey, Conab','conab')}
        L=['201303']
        while L[-1]<'202602':L.append(add(L[-1],1))
        b,se=pooled(t,L,6);se=max(se,P['pooled']['error']);p['all diesel moves']=.5*(1-erf(b/se/2**.5));say(f"all diesel moves, 2013 to November 2026: {b:+.4f} litres per kilo per 1,000 km, range {b-Z*se:+.4f} to {b+Z*se:+.4f} | before the war (seen when the plan was written) {P['pooled']['estimate']:+.4f} | truck, one way: 30 t {BIG}, 14 t {ONE}");h=0
        for i,k in enumerate(sorted(p,key=p.get)):h=max(h,min(1,p[k]*(len(p)-i)));say(f'  {k}: one-sided p {p[k]:.3f}, after Holm {h:.3f}')
        say('\nHOW BIG (a description, not a test)');sizes(t,war=True);out.write_text('\n'.join(LOG)+'\n');print('saved',out,sha(out))
    else:
        t=Tables();say('KNOWN RISES (seen before the plan was frozen)')
        for l in('202202','202307'):judge(t,l);say()
        say('HOW BIG, before any result');sizes(t)
