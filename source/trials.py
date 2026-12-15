"""One local regtest process per observation. All times in ns."""
import csv,datetime,fcntl,hashlib,json,os,platform,random,subprocess,sys,tempfile,time,stat
from pathlib import Path as P
SEED=344619
ARMS=[(name,mode) for mode in (1,2) for name in ('sl','equal','full')]
KEYS='group,position,arm,fixture,case,mode,core_sha,cpu,inputs,weight,block,hook_calls,direct_first'
MEASURES='block_wall,block_cpu,block_thread,sig_wall,sig_cpu,sig_thread,verifier_ns,verifier_calls,sighash_ns,sighash_calls,script_ns,script_calls,coins_ns,coins_calls'
def sha(path): return hashlib.sha256(P(path).read_bytes()).hexdigest()
def schedule(cycles):
    rng=random.Random(SEED)
    # Six rows of a balanced Williams crossover per fixture per cycle.
    g=0
    for cycle in range(cycles):
        rows=[]
        for fixture in range(3):
            labels=ARMS.copy();rng.shuffle(labels)
            for rot in range(6):
                order=[labels[(index+rot)%6] for index in [0,1,5,2,4,3]]
                rows.append((fixture,order,(cycle+rot+fixture)%2))
        rng.shuffle(rows)
        for fixture,order,direct_first in rows:
            for pos,(arm,mode) in enumerate(order):
                yield g,pos,arm,fixture,mode,direct_first
            g+=1

def timestamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def verify_files():
    global blocks
    blocks=json.loads(P('work/all/blocks.json').read_text())
    assert len(blocks)==9
    for name,b in blocks.items():
        for suffix,col in (('.bin','block_sha256'),('.data','records_sha256')):
            assert sha('work/all/'+name+suffix)==b[col]
    for i in range(3):
        eq=P(f'work/all/equal{i}.data').read_bytes()
        assert P(f'work/all/full{i}.data').read_bytes().startswith(eq)
def execute(job,action):
    g,pos,arm,fixture,mode,direct_first=job
    name=arm+str(fixture);b=blocks[name]
    binary={'original':'original','audit':'block','run':'block','profile':'profile'}[action]
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='p2mr-block-') as root:
        result=subprocess.run(['work/'+binary,name,str(mode),root,action,str(direct_first)],text=True,capture_output=True)
        if result.returncode:
            raise RuntimeError((job,action,result.returncode,result.stdout[-1300:],result.stderr[-900:]))
    fields=result.stdout.strip().split(',')
    assert len(fields)==(23 if action in ('run','profile') else 9),fields
    assert fields[:9]==[name,str(mode),['','standard','x86_shani(1way;2way)'][mode],str(cpu),str(b['inputs']),str(b['weight']),b['block'],str(0 if action=='original' else b['inputs']),str(direct_first)],fields
    return [g,pos,arm,fixture]+fields

def main():
    global cpu
    assert __debug__
    phase=sys.argv[1]
    out=P(sys.argv[2])
    out.mkdir(parents=True,exist_ok=True)
    available=sorted(os.sched_getaffinity(0))
    cpu=int(os.getenv('CPU',str(available[len(available)//2])))
    os.sched_setaffinity(0,{cpu})
    assert os.sched_getaffinity(0)=={cpu}
    verify_files()
    if phase=='checks':
        cases=list(schedule(1))
        with (out/'checks.csv').open('x') as f:
            w=csv.writer(f)
            w.writerow(['build']+KEYS.split(','))
            for stage in ('audit','original'):
                accepted=set()
                for job in cases:
                    key=job[2:5]
                    if key in accepted:continue
                    accepted.add(key)
                    w.writerow([stage]+execute(job,stage));f.flush()
                assert len(accepted)==18
                print(stage,len(accepted),'validated with active tip and coin checks',flush=True)
        return
    assert phase in ['run','profile']
    checks=list(csv.DictReader((out/'checks.csv').open()))
    assert len(checks)==36 and {x['block'] for x in checks}=={b['block'] for b in blocks.values()}
    lock='/tmp/bitcoin-overnight-benchmark.lock'
    info=dict(seed=SEED,phase=phase,compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
        flags=next(l.split(':')[1].strip() for l in P('/proc/cpuinfo').read_text().splitlines() if l.startswith('flags')),
        machine=next(l.split(':')[1].strip() for l in P('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),
        python=platform.python_version(),platform=platform.system()+' '+platform.release(),affinity=available,cpu=cpu,lock=lock,
        binaries={p:sha(p) for p in ['work/block','work/profile','work/original','work/v11/shrincs-native/build/compare.so','work/build/lib/libbitcoinkernel.a']})
    with open(lock,'a',opener=lambda p,flags:os.open(p,flags|os.O_NOFOLLOW,0o600)) as fd:
        assert stat.S_ISREG(os.fstat(fd.fileno()).st_mode)
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        info.update(acquired=timestamp(),load_start=os.getloadavg())
        try:
            with (out/(phase+'.csv')).open('x') as f:
                w=csv.writer(f)
                w.writerow((KEYS+','+MEASURES).split(','))
                for job in schedule(6 if phase=='run' else 1):
                    row=execute(job,phase)
                    w.writerow(row);f.flush()
                    if job[1]==5 and (job[0]+1)%6==0:
                        print(phase,job[0]+1,'groups complete',timestamp(),flush=True)
            info.update(end=timestamp(),load_end=os.getloadavg())
        finally:
            fcntl.flock(fd,fcntl.LOCK_UN)
    (out/(phase+'.json')).write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':main()
