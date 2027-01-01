"""Turns the downloaded files into small tables. Prints counts only. Prices after February 2026 go to files named depois_*.csv and are never shown.
  diesel_brasil.csv, diesel_estados.csv   R$ a litre, diesel S10, mean of the weeks whose middle day falls in the month (ANP)
  ipca_antes.csv, depois_ipca.csv         IBGE monthly price change, %, 16 regions, up to and after February 2026
  loja_antes.csv, depois_loja.csv         Conab shop price, R$/kg, 27 capitals, December 2025 to February 2026 and after
  preco_base.csv                          R$/kg in January-February 2026 for each food and state (see the end of this file)"""
import csv,datetime as dt,gzip,json
from pathlib import Path
import numpy as np,openpyxl
D=Path.home()/'Downloads/tokens4humanity/guerra-ao-prato/dados';O=D/'final-tabelas';CUT='202602'
def save(n,h,rows):
    with open(O/n,'w',newline='') as f:w=csv.writer(f);w.writerow(h);w.writerows(rows)
    print(n,len(rows),'rows')
# diesel
def weeks(f,sheet_state):
    ws=openpyxl.load_workbook(D/f,read_only=True,data_only=True).active;h=None;M={}
    for r in ws.iter_rows(values_only=True):
        if h is None:
            if r and any(str(c).strip().upper()=='DATA INICIAL' for c in r if c):
                h=[str(c).strip().upper() if c else '' for c in r];a=h.index('DATA INICIAL');p=next(i for i,c in enumerate(h) if c.startswith('PRODUTO'));v=next(i for i,c in enumerate(h) if 'REVENDA' in c and ('MÉDIO' in c or 'MEDIO' in c));s=next((i for i,c in enumerate(h) if c.startswith('ESTADO')),None)
            continue
        if r[p] and str(r[p]).strip().upper() in('OLEO DIESEL S10','ÓLEO DIESEL S10') and isinstance(r[v],(int,float)):
            M.setdefault((r[s].strip() if sheet_state else 'BRASIL',(r[a]+dt.timedelta(days=3)).strftime('%Y%m')),[]).append(float(r[v]))
    return {k:float(np.mean(x)) for k,x in M.items()}
FULL={'ACRE':'AC','ALAGOAS':'AL','AMAPA':'AP','AMAZONAS':'AM','BAHIA':'BA','CEARA':'CE','DISTRITO FEDERAL':'DF','ESPIRITO SANTO':'ES','GOIAS':'GO','MARANHAO':'MA','MATO GROSSO':'MT','MATO GROSSO DO SUL':'MS','MINAS GERAIS':'MG','PARA':'PA','PARAIBA':'PB','PARANA':'PR','PERNAMBUCO':'PE','PIAUI':'PI','RIO DE JANEIRO':'RJ','RIO GRANDE DO NORTE':'RN','RIO GRANDE DO SUL':'RS','RONDONIA':'RO','RORAIMA':'RR','SANTA CATARINA':'SC','SAO PAULO':'SP','SERGIPE':'SE','TOCANTINS':'TO'}
B=weeks('final-anp-brasil/semanal-brasil-desde-2013.xlsx',False);S=weeks('final-anp-estados/semanal-estados-desde-2013.xlsx',True)
save('diesel_brasil.csv',['month','brl_litre'],[(m,round(v,4)) for (_,m),v in sorted(B.items())])
save('diesel_estados.csv',['uf','month','brl_litre'],[(FULL[s],m,round(v,4)) for (s,m),v in sorted(S.items())])
print('states',len({s for s,_ in S}),'| states with no diesel price, December 2025 to November 2026:',[(FULL[s],m) for s in FULL for m in ('202512',*[f'2026{i:02}' for i in range(1,12)]) if (s,m) not in S])
# IBGE
FOOD={'12397':'salt','7173':'rice','7220':'sugar refined','7221':'sugar crystal','7385':'soy oil','12393':'UHT milk','107617':'chicken whole','107618':'chicken parts','7287':'pork','7392':'coffee','7293':'beef topside','7300':'beef chuck','7359':'milk powder'}
def ibge(f):
    o=[]
    for r in json.load(open(D/f'final-ibge-precos/{f}'))[0]['resultados']:
        c=next(iter(r['classificacoes'][0]['categoria']))
        for s in r['series']:
            for m,v in s['serie'].items():
                try:o.append((FOOD[c],s['localidade']['nome'][-2:],m,float(v)))
                except ValueError:pass                                       # "..." and "-" are missing
    return o
a=ibge('2012-2019.json')+ibge('2020-2026-02.json');b=ibge('depois-de-2026-02.json')
assert max(x[2] for x in a)==CUT and min(x[2] for x in b)>CUT
save('ipca_antes.csv',['food','uf','month','pct'],sorted(a));save('depois_ipca.csv',['food','uf','month','pct'],sorted(b))
have={};[have.setdefault((x[0],x[1]),set()).add(x[2]) for x in a+b]
W=['202512','202601','202602','202604','202605','202606'];n={f:sum(all(m in have.get((f,u),()) for m in W) for u in {x[1] for x in a}) for f in FOOD.values()};print('regions with all six months of the main test, by food:',n)
# Conab shop prices
CODE={'4693':'rice','4218':'sugar crystal','4222':'sugar refined','11871':'soy oil','4998':'UHT milk','6140':'chicken whole','4258':'chicken breast','15535':'chicken legs','6359':'pork chop','15590':'pork ribs','5502':'salt'}
def loja(b):
    for r in csv.reader(b.decode('latin1').splitlines()[1:],delimiter=';'):
        if len(r)>10 and 'VAREJO' in r[9] and r[2].strip() in CODE:yield CODE[r[2].strip()],r[4].strip(),r[7]+r[8].zfill(2),float(r[10].replace(',','.'))
c=sorted(loja((D/'final-conab-varejo/2026-12-31-PrecosMensalMunicipio.txt').read_bytes()));old=list(loja(gzip.decompress((D/'final-conab-varejo/2025-12-30-PrecosMensalMunicipio.txt.gz').read_bytes())))
save('loja_antes.csv',['item','ibge','month','brl_kg'],[x for x in c if x[2]<=CUT]);save('depois_loja.csv',['item','ibge','month','brl_kg'],[x for x in c if x[2]>CUT])
q={};[q.setdefault(x[0],{}).setdefault(x[2],set()).add(x[1]) for x in c];print('Conab capitals by item, Dec Jan Feb | Apr May Jun | Sep Oct Nov:',{k:' '.join(str(len(v.get(m,()))) for m in (*W[:3],))+' | '+' '.join(str(len(v.get(m,()))) for m in W[3:])+' | '+' '.join(str(len(v.get(m,()))) for m in('202609','202610','202611')) for k,v in q.items()})
# base prices, January-February 2026: a straight line of the shop price on the haul, fitted across capitals, because the same cents are a smaller percentage where the food is dearer.
# Fewer than 15 capitals: the median, the same everywhere. The fitted line is used, not each capital's own price, so that a price that was high by chance cannot pull the result.
UF27={'11':'RO','12':'AC','13':'AM','14':'RR','15':'PA','16':'AP','17':'TO','21':'MA','22':'PI','23':'CE','24':'RN','25':'PB','26':'PE','27':'AL','28':'SE','29':'BA','31':'MG','32':'ES','33':'RJ','35':'SP','41':'PR','42':'SC','43':'RS','50':'MS','51':'MT','52':'GO','53':'DF'}
km={(r['food'],r['to']):float(r['km'])/1000 for r in csv.DictReader(open(O/'rotas.csv'))};P={}
for x in c:
    if x[2] in('202601','202602') and x[0]!='salt':P.setdefault(x[0],{}).setdefault(UF27[x[1][:2]],[]).append(x[3])
# salt: only Sao Paulo was surveyed in January-February 2026. Use the 16 capitals of the old survey (August 2025), moved to January-February 2026 by IBGE's salt index.
I={};[I.setdefault(x[2],[]).append(np.log1p(x[3]/100)) for x in a if x[0]=='salt' and '202509'<=x[2]<=CUT];g=np.cumsum([np.mean(I[m]) for m in sorted(I)]);up=float(np.exp((g[-1]+g[-2])/2))
P['salt']={UF27[x[1][:2]]:[x[3]*up] for x in old if x[0]=='salt' and x[2]=='202508'};print('salt from August 2025 to January-February 2026: x',round(up,3),'| capitals',len(P['salt']))
ITEM={'salt':'salt','rice':'rice','sugar refined':'sugar refined','sugar crystal':'sugar crystal','soy oil':'soy oil','UHT milk':'UHT milk','chicken whole':'chicken whole','chicken parts':'chicken legs','pork':'pork chop'};rows=[]
for f,i in ITEM.items():
    y={u:float(np.mean(v)) for u,v in P[i].items()};m=float(np.median(list(y.values())));k=np.array([km[f,u] for u in y]);v=np.array(list(y.values()));b,a0=np.polyfit(k,v,1) if len(y)>=15 else (0.,m)
    print(f'{f:14s} capitals {len(y):2d} median {m:6.2f}',f'line {a0:.2f} + {b:+.2f} per 1,000 km, correlation {np.corrcoef(k,v)[0,1]:+.2f}' if len(y)>=15 else 'median used');rows+=[(f,u,round(a0+b*km[f,u],3)) for u in sorted(UF27.values())]
rows+=[(f,u,5.) for f in('coffee','beef topside','beef chuck','milk powder') for u in sorted(UF27.values())]                      # the four dear foods get a pretend price of R$ 5 (check only)
save('preco_base.csv',['food','uf','brl_kg'],rows)
q=json.load(open(D/'final-ibge-producao/populacao.json'))[0]['resultados'][0]['series'];n={UF27[z['localidade']['id']]:float(z['serie']['2025']) for z in q};save('populacao.csv',['uf','share'],[(u,round(v/sum(n.values()),6)) for u,v in sorted(n.items())])
