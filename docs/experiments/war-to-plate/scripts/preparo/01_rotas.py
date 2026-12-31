"""How far each food travels, without letting any state sell more than it makes. No price is read here.
For each food: every state sells its share of national output (IBGE, 2024), every state buys its share of the population (IBGE, 2025),
and near suppliers are preferred: before balancing, a supplier 150 km farther sells about a third as much.
150 km was chosen without any price: of six rules tried (nearest supplier, fewest total km, and 60, 150, 300, 600 km) it is the one closest to all the balanced ones
(correlation 0.92 to 0.99 without salt, after removing food and place).
Origin = centre of the state's output. Destination = the capital. Roads: OpenStreetMap through the public OSRM server. Salt: all from Mossoro.
Writes final-tabelas/fluxos.csv (food, from, to, share of the buyer's need, km) and final-tabelas/rotas.csv (food, buyer, mean km)."""
import csv,json,subprocess,time
from pathlib import Path
import numpy as np
D=Path.home()/'Downloads/tokens4humanity/guerra-ao-prato/dados';O=D/'final-tabelas'
UF={'11':'RO','12':'AC','13':'AM','14':'RR','15':'PA','16':'AP','17':'TO','21':'MA','22':'PI','23':'CE','24':'RN','25':'PB','26':'PE','27':'AL','28':'SE','29':'BA','31':'MG','32':'ES','33':'RJ','35':'SP','41':'PR','42':'SC','43':'RS','50':'MS','51':'MT','52':'GO','53':'DF'}
mun=list(csv.DictReader(open(D/'final-municipios/municipios.csv')));g={r['codigo_ibge']:(float(r['latitude']),float(r['longitude'])) for r in mun}
cap={UF[r['codigo_ibge'][:2]]:g[r['codigo_ibge']] for r in mun if r['capital']=='1'};us=sorted(cap)
j=lambda f:json.load(open(D/f'final-ibge-producao/{f}.json'))[0]['resultados'][0]['series']
pop={UF[q['localidade']['id']]:float(q['serie']['2025']) for q in j('populacao')};dem=np.array([pop[u] for u in us]);dem/=dem.sum()
CROPS=dict(rice='arroz',cane='cana',soy='soja',milk='leite',chicken='frango',pork='porco',coffee='cafe',cattle='boi')
FOOD={'rice':'rice','sugar refined':'cane','sugar crystal':'cane','soy oil':'soy','UHT milk':'milk','chicken whole':'chicken','chicken parts':'chicken','pork':'pork','coffee':'coffee','beef topside':'cattle','beef chuck':'cattle','milk powder':'milk'}
src={}
for c,f in CROPS.items():
    a={}
    for q in j(f):
        i=q['localidade']['id'];v=q['serie']['2024']
        if v.isdigit() and int(v)>0 and i in g:a.setdefault(UF[i[:2]],[]).append((float(v),*g[i]))
    src[c]={u:(sum(x[0] for x in l),sum(x[0]*x[1] for x in l)/sum(x[0] for x in l),sum(x[0]*x[2] for x in l)/sum(x[0] for x in l)) for u,l in a.items()}
src['salt']={'RN':(1.,-5.1880,-37.3441)}
pts=[(c,u,*src[c][u][1:]) for c in src for u in sorted(src[c])];km={}
for n in range(0,len(pts),60):
    P=pts[n:n+60];co=[(p[2],p[3]) for p in P]+[cap[u] for u in us];f=D/f'final-estradas/osrm_{n:03}.json'
    if not f.exists():
        url='https://router.project-osrm.org/table/v1/driving/'+';'.join(f'{b:.4f},{a:.4f}' for a,b in co)+'?annotations=distance&sources='+';'.join(map(str,range(len(P))))+'&destinations='+';'.join(map(str,range(len(P),len(co))))
        subprocess.run(['curl','-sS','--fail','-m','50','-A','research-check/1.0','-o',str(f),url],check=True);(D/f'final-estradas/osrm_{n:03}.url').write_text(url);time.sleep(2)
    for p,row in zip(P,json.load(open(f))['distances']):
        for u,x in zip(us,row):km[p[0],p[1],u]=np.nan if x is None else x/1000
print('origins',len(pts),'pairs',len(km),'pairs with no road',sum(np.isnan(v) for v in km.values()))
THETA=150                                                                                   # km: before balancing, a supplier 150 km farther sells about a third as much
def flow(c):
    """balanced gravity flows: rows add to what each state makes, columns to what each state eats"""
    o=sorted(src[c]);s=np.array([src[c][u][0] for u in o]);s/=s.sum();d=np.array([[km[c,a,b] for b in us] for a in o]);assert np.isfinite(d).all()
    if c=='salt':return o,np.array([dem]),d
    M=-d/THETA;h=np.zeros(len(us));lse=lambda z,ax:np.log(np.exp(z-z.max(ax,keepdims=True)).sum(ax))+z.max(ax)
    for _ in range(100000):
        f=np.log(s)-lse(M+h[None],1);h1=np.log(dem)-lse(M+f[:,None],0);e=abs(h1-h).max();h=h1
        if e<1e-10:break
    x=np.exp(M+f[:,None]+h[None]);assert e<1e-10 and abs(x.sum(1)-s).max()<1e-6 and abs(x.sum(0)-dem).max()<1e-6;return o,x,d
with open(O/'fluxos.csv','w',newline='') as f1,open(O/'rotas.csv','w',newline='') as f2:
    a=csv.writer(f1);b=csv.writer(f2);a.writerow(['food','from','to','share','km']);b.writerow(['food','to','km'])
    for food,c in [('salt','salt'),*FOOD.items()]:
        o,x,d=flow(c);x=x/x.sum(0)
        for k,u in enumerate(us):
            for i,s in enumerate(o):
                if x[i,k]>1e-6:a.writerow([food,s,u,round(x[i,k],6),round(d[i,k],1)])
            b.writerow([food,u,round((x[:,k]*d[:,k]).sum(),1)])
        if food in('rice','sugar crystal','soy oil','UHT milk','chicken whole','pork','salt'):print(food,'national mean km',round(float((dem*(x*d).sum(0)).sum())),{u:round(float((x[:,us.index(u)]*d[:,us.index(u)]).sum())) for u in('RS','PR','SP','RJ','MG','ES','GO','DF','MS','BA','SE','PE','CE','MA','PA','AC')})
