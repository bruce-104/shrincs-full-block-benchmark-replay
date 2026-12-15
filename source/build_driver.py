"""Compile narrowly scoped test hooks without editing the research checkout."""
from pathlib import Path as P
import json,sys,subprocess,shlex,concurrent.futures
base=P('work/core/src')
build=P('work/build')
src=P('source').resolve()
def only(s,b,a):
    assert s.count(b)==1, (b,s.count(b))
    return s.replace(b,a)
s=(base/'script/interpreter.cpp').read_text()
s=only(s,'    return pubkey.VerifySchnorr(sighash, sig);','    return replay::verify(false, {sighash.begin(),32}, {pubkey.data(),pubkey.size()}, sig);')
s=only(s,'    return shrincs::Verify(msg, sig, {}, pubkey);','    return replay::verify(true, msg, pubkey, sig);')
s=only(s,'    uint8_t ext_flag;','    RB_SCOPE(r_hash, HASH);\n    uint8_t ext_flag;')
P('work/test_interpreter.cpp').write_text('#include "hooks.h"\n'+s)
s=(base/'validation.cpp').read_text()
s=only(s,'    if (tx.IsCoinBase()) return true;\n\n    if (pvChecks)', '    if (tx.IsCoinBase()) return true;\n    RB_SCOPE(r_script,SCRIPT);\n\n    if (pvChecks)')
s=only(s,'        std::vector<CTxOut> spent_outputs;\n        spent_outputs.reserve(tx.vin.size());','        RB_SCOPE(r_load,COIN);\n        std::vector<CTxOut> spent_outputs;\n        spent_outputs.reserve(tx.vin.size());')
s=only(s,'        txdata.Init(tx, std::move(spent_outputs));','        {RB_SCOPE(r_pre,HASH); txdata.Init(tx, std::move(spent_outputs));}')
s=only(s,'            CAmount txfee = 0;\n            TxValidationState tx_state;', '            RB_SCOPE(r_inputs,COIN);\n            CAmount txfee = 0;\n            TxValidationState tx_state;')
s=only(s,'        if (p2mr_active && !tripwire_tripped && !trips_tripwire && !tx.IsCoinBase()) {','        RB_SCOPE(r_update,COIN);\n        if (p2mr_active && !tripwire_tripped && !trips_tripwire && !tx.IsCoinBase()) {')
P('work/test_validation.cpp').write_text('#include "hooks.h"\n'+s)
commands=json.loads((build/'compile_commands.json').read_text())
def compile_obj(spec):
    orig,custom,obj,flags=spec
    [c]=[e for e in commands if e['file'].endswith('/src/'+orig+'.cpp') and 'bitcoinkernel.dir' in e['command']]
    cmd=shlex.split(c['command'])
    cmd=cmd[:cmd.index('-o')]+['-I'+str(src),'-I'+str(P('work/v11/shrincs-native/src').resolve()),*flags,'-c',str(P(custom).resolve()),'-o',str(P('work/'+obj+'.o').resolve())]
    subprocess.run(cmd,cwd=c['directory'],check=True)
def link(name,objs):
    subprocess.run(['g++','-o','work/'+name,*['work/'+o+'.o' for o in objs],str(build/'lib/libbitcoinkernel.a'),'-pthread','-ldl','-Wl,--exclude-libs,ALL'],check=True)
prof=['-DPROFILE_BLOCK=1']
if 'profile' in sys.argv:
    items=[('script/interpreter','work/test_interpreter.cpp','pi',prof),('validation','work/test_validation.cpp','pv',prof),('validation','source/driver.cpp','pd',prof)]
else:
    items=[('validation','source/driver.cpp','d',[])]
    if 'driver' not in sys.argv:items.append(('script/interpreter','work/test_interpreter.cpp','i',[]))
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    list(pool.map(compile_obj,items))
if 'profile' in sys.argv:link('profile',['pd','pi','pv'])
else:
    link('block',['d','i'])
    link('original',['d'])
