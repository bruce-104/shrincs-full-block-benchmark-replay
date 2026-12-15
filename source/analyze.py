"""Recheck raw evidence and recompute all tables. No dependencies outside Python."""
from pathlib import Path as P
import sys,json,csv,math,statistics,collections
from trials import ARMS,schedule,SEED
assert __debug__
def read(p):return list(csv.DictReader(p.open(newline='')))
def save(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        for row in rows:w.writerow({k:round(v,6) if type(v)==float else v for k,v in row.items()})
def q(v,pct):return sorted(v)[math.ceil(len(v)*pct/100)-1]
def median(v):return statistics.median(v)
def meta(a,m):return dict(arm=a,backend='SHA-NI' if m==2 else 'portable')
def dist(v):
    return dict(n=len(v),median=median(v),p25=q(v,25),p75=q(v,75),p95=q(v,95),minimum=min(v),maximum=max(v))
def main(src,dest):
    blocks=json.loads((src/'blocks.json').read_text())
    assert len(blocks)==9 and len({i['block'] for i in blocks.values()})==9
    dest.mkdir(exist_ok=True,parents=True)
    for name,b in blocks.items():
        w=6418 if name.startswith('sl') else 686
        assert b['inputs']==(5829 if name.startswith('full') else 623)
        assert b['base']*3+b['bytes']==b['weight']==b['inputs']*w+944<=4000000
        assert name.startswith('equal') or b['weight']+w>4000000
    def validate(r,original=False):
        b=blocks[r['case']]
        assert r['case']==r['arm']+r['fixture'] and r['block']==b['block']
        assert int(r['inputs'])==b['inputs'] and int(r['weight'])==b['weight']
        assert int(r['hook_calls'])==(0 if original else b['inputs'])
        assert r['core_sha']=={'1':'standard','2':'x86_shani(1way;2way)'}[r['mode']]
    checks=read(src/'checks.csv')
    assert len(checks)==36
    for r in checks:validate(r,r['build']=='original')
    assert {(r['build'],r['case'],r['mode']) for r in checks}=={(stage,b,m) for b in blocks for m in '12' for stage in ['audit','original']}
    summary=[];paired=[];diag=[];strata=[]
    previous=None
    for phase,cycles in [('run',6),('profile',1)]:
        info=json.loads((src/(phase+'.json')).read_text())
        assert info['phase']==phase and info['seed']==SEED and info['acquired']<info['end']
        assert info['lock']=='/tmp/bitcoin-overnight-benchmark.lock' and 'sha_ni' in info['flags']
        if previous:
            for k in ['machine','cpu','compiler','binaries']:assert info[k]==previous[k]
        previous=info
        raw=read(src/(phase+'.csv'))
        data=collections.defaultdict(list)
        for r,job in zip(raw,schedule(cycles),strict=True):
            validate(r)
            assert tuple(r[x] for x in ('group','position','arm','fixture','mode','direct_first'))==tuple(map(str,job))
            assert int(r['cpu'])==info['cpu']
            n=int(r['inputs'])
            for k in ['block_wall','block_cpu','block_thread','sig_wall','sig_cpu','sig_thread','verifier_ns','verifier_calls','sighash_ns','sighash_calls','script_ns','script_calls','coins_ns','coins_calls']:
                r[k]=int(r[k])
            assert min(r[x] for x in ['block_wall','block_cpu','block_thread'])>0
            if phase=='run':
                assert min(r[x] for x in ['sig_wall','sig_cpu','sig_thread'])>0
                assert all(v==0 for k,v in r.items() if k.endswith('_ns') or (k.endswith('_calls') and k!='hook_calls'))
            else:
                assert [r[k+'_calls'] for k in ['verifier','sighash','script','coins']]==[n,2*n,n,3*n+1]
                assert r['sig_cpu']==r['sig_wall']==r['sig_thread']==0
                r['rest_ns']=r['block_wall']-sum(r[k+'_ns'] for k in ['verifier','sighash','script','coins'])
                assert all(r[k+'_ns']>0 for k in ['verifier','sighash','script','coins','rest'])
            data[(r['arm'],int(r['mode']))].append(r)
        assert len(raw)==108*cycles and set(data)==set(ARMS)
        for arm,mode in ARMS:
            rows=data[arm,mode]
            assert [int(r['group']) for r in rows]==list(range(18*cycles))
            assert set(collections.Counter(r['position'] for r in rows).values())=={cycles*3}
            assert sum(int(r['direct_first']) for r in rows)==9*cycles
            if phase=='run':
                for k in ['block_wall','block_cpu','block_thread','sig_wall','sig_cpu','sig_thread']:
                    vals=[r[k]/1e6 for r in rows]
                    summary.append(dict(**meta(arm,mode),metric=k,unit='ms',**dist(vals)))
                for key in ['fixture','direct_first']:
                    for value in sorted(set(r[key] for r in rows)):
                        sub=[r for r in rows if r[key]==value]
                        strata.append(dict(**meta(arm,mode),by=key,value=value,n=len(sub),**{k+'_ms':median(r[k]/1e6 for r in sub) for k in ['sig_cpu','block_cpu','block_wall']}))
            else:
                for k in ['verifier','sighash','script','coins','rest']:
                    v=[r[k+'_ns']/1e6 for r in rows]
                    shares=[100*r[k+'_ns']/r['block_wall'] for r in rows]
                    diag.append(dict(**meta(arm,mode),component=k,n=len(rows),median_ms=median(v),p25_ms=q(v,25),p75_ms=q(v,75),median_share_pct=median(shares),p25_pct=q(shares,25),p75_pct=q(shares,75)))
        if phase=='run':
            cases=[(('sl',m),(control,m)) for m in (1,2) for control in ['equal','full']]
            cases.extend([((a,2),(a,1)) for a in ['sl','equal','full']])
            for first,second in cases:
                for metric in ['block_wall','block_cpu','sig_cpu']:
                    ratios=[];deltas=[]
                    for x,y in zip(data[first],data[second],strict=True):
                        assert (x['group'],x['fixture'])==(y['group'],y['fixture'])
                        ratios.append(x[metric]/y[metric])
                        deltas.append((x[metric]-y[metric])/1e6)
                    paired.append(dict(numerator='%s_%d'%first,denominator='%s_%d'%second,metric=metric,
                        median_delta_ms=median(deltas),faster=sum(d<0 for d in deltas),**{'ratio_'+k:v for k,v in dist(ratios).items()}))
        print(phase,len(raw),'blocks,',sum(int(r['hook_calls']) for r in raw),'successful in-kernel calls')
    for name,rows in [('summary',summary),('paired',paired),('strata',strata),('breakdown',diag)]:save(dest/(name+'.csv'),rows)
    print('Validated schedules, weights, hash modes, call counts, block identities and disjoint profiling intervals.')
if __name__=='__main__':main(P(sys.argv[1]),P(sys.argv[2]))
