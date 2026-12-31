"""Links 1 to 4 of the chain (ships, world prices, import price, pump). No food price is read here.
"Arrived" = the first month (week, for diesel) outside the range of the 12 months (52 weeks) before, if the next two stay outside on the same side."""
import json,datetime as dt
from pathlib import Path
import openpyxl
D=Path.home()/'Downloads/tokens4humanity/guerra-ao-prato/dados'
def arrived(s,n=12):
    k=sorted(s)
    for i in range(n,len(k)-2):
        b=[s[q] for q in k[i-n:i]];hi,lo=max(b),min(b)
        if k[i]>='202603' and (all(s[k[i+j]]>hi for j in range(3)) or all(s[k[i+j]]<lo for j in range(3))):return k[i],round(lo,2),round(hi,2),[round(s[k[i+j]],2) for j in range(3)]
ships={f"{a['year']}{a['month']:02}":a['m'] for a in (x['attributes'] for x in json.load(open(D/'final-portwatch/ormuz-mensal.json'))['features'])}
R=list(openpyxl.load_workbook(D/'final-banco-mundial/CMO-Historical-Data-Monthly.xlsx',read_only=True,data_only=True)['Monthly Prices'].iter_rows(values_only=True))
h=next(r for r in R if r and any('Brent' in str(c) for c in r if c));ib=next(i for i,c in enumerate(h) if c and 'Brent' in str(c));iu=next(i for i,c in enumerate(h) if c and str(c).strip().startswith('Urea'))
wb=lambda j:{str(r[0]).replace('M',''):float(r[j]) for r in R if r and r[0] and str(r[0])[4:5]=='M' and isinstance(r[j],(int,float))}
brent,urea=wb(ib),wb(iu)
L=[x for x in json.load(open(D/'final-comexstat/ureia.json'))['data']['list'] if x['coNcm'].startswith('310210')]
kg={};us={}
for x in L:
    m=x['year']+x['monthNumber'].zfill(2);kg[m]=kg.get(m,0)+float(x['metricKG']);us[m]=us.get(m,0)+float(x['metricFOB'])
imp={m:1000*us[m]/kg[m] for m in kg}
W=list(openpyxl.load_workbook(D/'final-anp-brasil/semanal-brasil-desde-2013.xlsx',data_only=True).active.iter_rows(values_only=True));i=next(j for j,r in enumerate(W) if r[0]=='DATA INICIAL')
dz={r[0].strftime('%Y%m%d'):float(r[5]) for r in W[i+1:] if r[2]=='OLEO DIESEL S10'}
for n,s,k in(('ships a day, Hormuz',ships,12),('Brent, US$',brent,12),('urea, World Bank, US$/t',urea,12),('urea landed in Brazil, FOB US$/t',imp,12),('diesel S10, R$/l, weekly',dz,52)):
    late={m:round(v,2) for m,v in sorted(s.items()) if m[:6]>='202601'};print(n,'| arrived:',arrived(s,k),'|',late if k==12 else {m:late[m] for m in list(late)[:20]});print()
G={'Saudi':0};c=lambda y:{}
tot={y:sum(float(x['metricKG']) for x in L if x['year']==y and 4<=int(x['monthNumber'])<=11) for y in('2025','2026')}
by={}
for x in L:
    if 4<=int(x['monthNumber'])<=11 and x['year'] in tot:by.setdefault(x['country'],{}).setdefault(x['year'],0);by[x['country']][x['year']]+=float(x['metricKG'])/tot[x['year']]
print('urea origin shares, April to November',{k:{y:round(100*z,1) for y,z in v.items()} for k,v in sorted(by.items(),key=lambda t:-max(t[1].values()))[:14]})
