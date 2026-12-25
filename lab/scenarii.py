import json,subprocess,datetime as d,random,statistics as S
B="https://eea.okx.com/api/v5/market/history-candles?bar=1Dutc&limit=100&instId="
def hist(p):
    o={};after=""
    while True:
        r=json.loads(subprocess.run(["curl","-s","-m","15",B+p+after],capture_output=True,text=True).stdout)["data"]
        if not r: break
        for x in r: o[d.datetime.fromtimestamp(int(x[0])/1e3,d.UTC).date()]=float(x[4])
        after="&after="+r[-1][0]
        if min(o)<d.date(2024,8,1): break
    return {k:v for k,v in o.items() if k>=d.date(2024,8,1)}
b,e=hist("BTC-EUR"),hist("ETH-EUR"); days=sorted(set(b)&set(e)); F=1-.0025
assert (days[-1]-days[0]).days+1==len(days),"gaps"
q=(500*F/b[days[0]],500*F/e[days[0]]); hold=[q[0]*b[x]+q[1]*e[x] for x in days]
firsts=[x for i,x in enumerate(days) if i==0 or x.month!=days[i-1].month]; part=1000/len(firsts)
qb=qe=0;cash=1000;dca=[]
for x in days:
    if x in firsts: cash-=part;qb+=part/2*F/b[x];qe+=part/2*F/e[x]
    dca.append(cash+qb*b[x]+qe*e[x])
def dd(v):
    m=v[0];w=0
    for x in v: m=max(m,x);w=min(w,x/m-1)
    return w*100
print(days[0],days[-1],len(days),"buys",len(firsts)); print("hold",hold[-1],dd(hold),"dca",dca[-1],dd(dca))
random.seed(7);out={}
N=120;C=.005/.03  # cost in R: 0.5% round trip / 3% stop
for n,w in(("slab",.40),("modest",.48),("bun",.54)):
    runs=[];dds=[];stop=0
    for _ in range(10000):
        c=1000;pk=c;p=[c];off=False;md=0
        for _ in range(N):
            if not off:
                c*=1+.005*((1.5 if random.random()<w else -1)-C);pk=max(pk,c);md=min(md,c/pk-1);off=c<=pk*.85
            p.append(c)
        runs.append(p);dds.append(md);stop+=off
    band=[[round(S.quantiles([r[t] for r in runs],n=20)[k]) for k in(0,9,18)] if t else[1000]*3 for t in range(0,N+1,10)]
    out[n]=band;print(n,"exp R",round(w*1.5-(1-w)-C,3),"final p5/p50/p95",band[-1],"loss%",sum(r[-1]<1000 for r in runs)/100,"stop%",stop/100,"median dd",round(S.median(dds)*100,1))
ix=sorted(set(range(0,len(days),7))|{len(days)-1})
json.dump({"d":[str(days[i]) for i in ix],"hold":[round(hold[i]) for i in ix],"dca":[round(dca[i]) for i in ix],"mc":out},open("sim.json","w"))
