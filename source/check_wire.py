"""Recompute committed P2MR roots, transaction data and digests from the wire files."""
import sys,struct,io,json,hashlib,collections
from pathlib import Path as P
sys.path[:0]=['work/core/test/functional','work/v11/shrincs-native/stock']
from test_framework.messages import CBlock,ser_string
from test_framework.script import TaggedHash,TaprootSignatureHash
from impl import shrincs as ref
assert __debug__
root=P('work/all')
blocks=json.loads((root/'blocks.json').read_text())
def unpack(buf):
    s=io.BytesIO(buf)
    blk=CBlock()
    blk.deserialize(s)
    assert not s.read() and blk.serialize()==buf and blk.is_valid()
    return blk
def h(buf):return hashlib.sha256(buf).hexdigest()
def check(blk,prev):
    assert blk.hashPrevBlock==prev and blk.hashMerkleRoot==blk.calc_merkle_root()
    c=blk.vtx[0]
    nonce,=c.wit.vtxinwit[0].scriptWitness.stack
    raw=blk.calc_witness_merkle_root().to_bytes(32,'little')+nonce
    assert c.vout[-1].scriptPubKey==bytes.fromhex('6a24aa21a9ed')+hashlib.sha256(hashlib.sha256(raw).digest()).digest()
prev=int('0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206',16)
history=(root/'history.bin').read_bytes()
f=io.BytesIO(history)
coins={}
for height in range(1,201):
    b=unpack(f.read(struct.unpack('<I',f.read(4))[0]))
    check(b,prev);prev=b.hash_int
    cb,=b.vtx
    if height<=100:
        for j in range(1,61):
            assert cb.vout[j].nValue==80000000
            coins[cb.txid_int,j]=cb.vout[j]
assert len(coins)==6000 and not f.read()
snapshots={};spent={};seen=set();allmsgs=set()
for name,info in sorted(blocks.items()):
    buf=(root/(name+'.bin')).read_bytes()
    assert h(buf)==info['block_sha256']
    b=unpack(buf);check(b,prev)
    pq=name.startswith('sl')
    n=5829 if name.startswith('full') else 623
    wu=[686,6418][pq]
    assert b.hash_hex==info['block'] and b.get_weight()==info['weight']==944+n*wu<=4000000
    assert len(buf)==info['bytes'] and len(b.serialize(with_witness=False))==info['base']
    assert n==info['inputs']==len(b.vtx)-1 and (name.startswith('equal') or b.get_weight()+wu>4000000)
    packed=bytearray();origin=[];ids=set();used=[];pubs=set()
    for tx in b.vtx[1:]:
        assert tx.get_weight()==wu and len(tx.serialize_without_witness())==137
        x,=tx.vin
        assert len(tx.vout)==2 and not x.scriptSig and all(len(o.scriptPubKey)==34 for o in tx.vout)
        outpoint=(x.prevout.hash,x.prevout.n)
        spent_out=coins[outpoint]
        assert spent_out.nValue-sum(o.nValue for o in tx.vout)==2000
        z,script,control=tx.wit.vtxinwit[0].scriptWitness.stack
        assert z[-1]==1 and len(z)==[65,5778][pq] and len(control)==33
        lv=0xc2 if pq else 0xc0
        assert control[0]==lv+1 and len(script)==[34,51][pq]
        assert script.startswith(b'\x31\x01' if pq else b'\x20') and script.endswith(b'\xac')
        leaf=TaggedHash('TapLeaf',bytes([lv])+ser_string(script))
        merkle=TaggedHash('TapBranch',b''.join(sorted([leaf,control[1:]])))
        assert spent_out.scriptPubKey==b'\x52\x20'+merkle
        m=TaprootSignatureHash(tx,[spent_out],1,scriptpath=True,leaf_script=script,codeseparator_pos=0xffffffff,leaf_ver=lv,key_version=int(pq))
        k=script[2:-1] if pq else script[1:-1]
        if pq:
            assert z[0]==255 and m not in seen
            if '--reference' in sys.argv:assert ref.shrincs_verify(m,z[:-1],b'',k)
            seen.add(m)
        if not name.startswith('equal'):
            assert m not in allmsgs
            allmsgs.add(m)
        pubs.add(k);packed+=m+k+z[:-1];ids.add(tx.txid);used.append(outpoint);origin.append(tx.serialize_without_witness())
    assert len(pubs)==8 and len(ids)==n==len(set(used)) and h(packed)==info['records_sha256']
    result=root/(name+'.data')
    if '--rebuild' in sys.argv and not result.exists():result.write_bytes(packed)
    assert bytes(packed)==result.read_bytes()
    spent[name]=used;snapshots[name]=origin
    print(name, n, b.get_weight(), b.hash_hex)
for i in '012':
    for data in (spent,snapshots):assert data['sl'+i]==data['equal'+i]==data['full'+i][:623]
assert len(seen)==3*623 and len(allmsgs)==3*(5829+623)
print('Checked 200 funding blocks and 9 full or matched target blocks. Unique digests',len(allmsgs))
print('Public fixture history SHA256',h(history))
if '--reference' in sys.argv: print('Verified against published Python reference',len(seen))
