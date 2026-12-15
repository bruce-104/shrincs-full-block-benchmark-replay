// Offline regtest, linked only to libbitcoinkernel. One new chainstate per process.
#include "hooks.h"
#include <bitcoin-build-config.h>
#include <validation.h>
#include <logging.h>
#include <chain.h>
#include <consensus/validation.h>
#include <crypto/sha256.h>
#include <kernel/caches.h>
#include <kernel/chainparams.h>
#include <kernel/context.h>
#include <kernel/notifications_interface.h>
#include <node/chainstate.h>
#include <node/blockstorage.h>
#include <streams.h>
#include <util/fs.h>
#include <util/signalinterrupt.h>
#include <dlfcn.h>
#include <sched.h>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
#include <shrincs.h>

struct secp256k1_context_struct;
using Sec=secp256k1_context_struct;
using U=unsigned char;
using Vec=std::vector<U>;
using replay::now;
using replay::u64;
#define NEED(x) do { if (!(x)) throw std::runtime_error(std::string(#x)+" at "+std::to_string(__LINE__)); } while(0)
namespace replay {
int mode{};
bool audit{},pq{};
size_t count{},stride{};
Vec records;
const Sec *ctx{};
const Sec* (*mk)(int);
void (*release_ctx)(Sec*);
int (*schnorr)(const Sec*,const U*,size_t,const U*,const U*);
decltype(&shrincs_verify_ex) sl;
template <typename F> void find(void* handle,const char* name,F& ptr) {
    ptr=reinterpret_cast<F>(dlsym(handle,name)); NEED(ptr);
}
void setup() {
    void *lib=dlopen("work/v11/shrincs-native/build/compare.so",RTLD_LOCAL|RTLD_NOW);
    if (!lib) throw std::runtime_error(dlerror());
    find(lib,"shrincs_verify_ex",sl); find(lib,"schnorr_once",schnorr);
    find(lib,"benchmark_context",mk); find(lib,"benchmark_release",release_ctx);
    decltype(&shrincs_backend_available) available{};
    find(lib,"shrincs_backend_available",available);
    int (*auto_mode)(){}; find(lib,"auto_mode",auto_mode);
    NEED(available(shrincs_backend(mode))==1 && auto_mode()==2);
    ctx=mk(mode);NEED(ctx);
    // The release selects the same explicit compression function for both primitives.
    int (*probe)(int,const U*,size_t,uint32_t*){};
    find(lib,"compression_check",probe);
    U data[64]{}; data[0]='a';data[1]='b';data[2]='c';data[3]=0x80;data[63]=24;
    uint32_t st[]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    const uint32_t good[]={0xba7816bf,0x8f01cfea,0x414140de,0x5dae2223,0xb00361a3,0x96177a9c,0xb410ff61,0xf20015ad};
    NEED(probe(mode,data,sizeof(data),st)==1 && !memcmp(st,good,sizeof(st)));
}
inline bool one(bool stateless,const U* m,const U* k,const U* z) {
    return stateless ? sl(m,32,z,5777,nullptr,0,k,48,shrincs_backend(mode))==1 : schnorr(ctx,m,32,k,z)==1;
}
bool verify(bool stateless, Bytes msg, Bytes pub, Bytes sig) {
    RB_SCOPE(r_sig,SIG);
    if(stateless!=pq || msg.size()!=32 || pub.size()!=(pq?48:32) || sig.size()!=(pq?5777:64)) return false;
    if (audit) {
        NEED((count+1)*stride<=records.size());
        const U* expected=records.data()+count*stride;
        NEED(!memcmp(expected,msg.data(),32));
        NEED(!memcmp(expected+32,pub.data(),pub.size()));
        NEED(!memcmp(expected+32+pub.size(),sig.data(),sig.size()));
    }
    ++count;
    return one(stateless,msg.data(),pub.data(),sig.data());
}
}
Vec readfile(const std::string& file) {
    std::ifstream f(file,std::ios::binary|std::ios::ate);
    NEED(f && f.tellg()>0); Vec v(static_cast<size_t>(f.tellg()));
    f.seekg(0);NEED(f.read(reinterpret_cast<char*>(v.data()),v.size()));return v;
}
std::shared_ptr<CBlock> decode(replay::Bytes bytes) {
    DataStream stream{bytes};
    auto b=std::make_shared<CBlock>();stream>>TX_WITH_WITNESS(*b);
    NEED(stream.empty() && !b->fChecked && !b->m_checked_merkle_root && !b->m_checked_witness_commitment);
    return b;
}
struct Stats {
    u64 wall=0,thread=0,cpu=0;
    template <typename F> void run(F f){
        const auto w=now(CLOCK_MONOTONIC),p=now(CLOCK_PROCESS_CPUTIME_ID),t=now(CLOCK_THREAD_CPUTIME_ID);
        f();
        thread=now(CLOCK_THREAD_CPUTIME_ID)-t;cpu=now(CLOCK_PROCESS_CPUTIME_ID)-p;wall=now(CLOCK_MONOTONIC)-w;
    }
};
int main(int argc,char** argv) try {
    using namespace replay;
    NEED(argc==6);
    const std::string name=argv[1],action=argv[4];
    mode=std::stoi(argv[2]);NEED(mode==1 || mode==2);
    const bool plain=action=="original",direct_first=std::stoi(argv[5])!=0;
    audit=action=="audit";
    NEED(plain || audit || action=="run" || action=="profile");
    pq=name.starts_with("sl");
    const bool full=name.starts_with("full");
    const size_t n=full?5829:623;
    const std::string dir="work/all/";
    records=readfile(dir+name+".data");stride=pq?5857:128;
    NEED(records.size()==n*stride);
    kernel::Context context;
    auto path=SHA256AutoDetect(mode==1?sha256_implementation::STANDARD:sha256_implementation::USE_SSE4_AND_SHANI);
    NEED(path==(mode==1?"standard":"x86_shani(1way;2way)"));
    if (!plain) setup();
    const int cpu=sched_getcpu();
    CChainParams::RegTestOptions opts{};
    opts.dep_opts.activation_heights[Consensus::DEPLOYMENT_P2MR]=1;
    opts.dep_opts.activation_heights[Consensus::DEPLOYMENT_HASHCOVER]=1;
    auto params=CChainParams::RegTest(opts);
    fs::path root{fs::absolute(fs::PathFromString(argv[3]))};
    NEED(fs::create_directories(root/"blocks"));
    kernel::Notifications notices;
    util::SignalInterrupt stop;
    kernel::CacheSizes sizes{64ULL<<20};
    ChainstateManager::Options cmopt{.chainparams=*params,.datadir=root,.assumed_valid_block=uint256{},.notifications=notices,.worker_threads_num=0,.prevoutfetch_threads_num=0,.script_execution_cache_bytes=2u<<20,.signature_cache_bytes=2u<<20};
    node::BlockManager::Options bmopt{.chainparams=*params,.blocks_dir=root/"blocks",.notifications=notices,.block_tree_db_params=DBParams{.path=root/"blocks"/"index",.cache_bytes=sizes.block_tree_db,.memory_only=true}};
    ChainstateManager chain{stop,cmopt,bmopt};
    node::ChainstateLoadOptions load{};
    load.coins_db_in_memory=true;
    auto [s,err]=node::LoadChainstate(chain,sizes,load);
    if (s!=node::ChainstateLoadStatus::SUCCESS) throw std::runtime_error(err.original);
    NEED(std::get<0>(node::VerifyLoadedChainstate(chain,load))==node::ChainstateLoadStatus::SUCCESS);
    NEED(chain.ActivateBestChains());
    auto history=readfile(dir+"history.bin");
    size_t off=0;
    for(int i=1;i<=200;++i) {
        uint32_t len=0;NEED(off+4<=history.size());memcpy(&len,history.data()+off,4);off+=4;
        NEED(off+len<=history.size());
        auto h=decode({history.data()+off,len});off+=len;
        bool added=false;NEED(chain.ProcessNewBlock(h,true,true,&added) && added);
    }
    NEED(off==history.size() && count==0);
    auto block=decode(readfile(dir+name+".bin"));
    const int64_t weight=GetBlockWeight(*block);
    NEED(block->vtx.size()==n+1 && weight==int64_t(944+n*(pq?6418:686)));
    NEED(HasValidProofOfWork({static_cast<const CBlockHeader*>(block.get()),1},params->GetConsensus()));
    {
        LOCK(chain.GetMutex());
        NEED(chain.ActiveChain().Height()==200);
        const auto flags=GetBlockScriptFlags(*chain.ActiveChain().Tip(),chain);
        NEED((flags & SCRIPT_VERIFY_P2MR)!=0 && (flags & SCRIPT_VERIFY_P2MR_TAPSCRIPT)!=0 && (flags & SCRIPT_VERIFY_TAPROOT)!=0);
        auto& coins=chain.ActiveChainstate().CoinsTip();
        for (size_t j=1;j<=n;++j) {
            auto& tx=*block->vtx[j];
            NEED(tx.vin.size()==1 && tx.vout.size()==2 && GetTransactionWeight(tx)==(pq?6418:686));
            const auto& coin=coins.AccessCoin(tx.vin[0].prevout);
            NEED(!coin.IsSpent() && coin.IsCoinBase() && coin.out.nValue==80000000);
            const auto& stack=tx.vin[0].scriptWitness.stack;
            NEED(stack.size()==3 && stack[0].size()==(pq?5778:65) && stack[0].back()==1 && stack[1].size()==(pq?51:34) && stack[2].size()==33);
        }
    }
    Stats direct,total;
    auto sigloop=[&](size_t limit){
        size_t valid=0;
        for(size_t j=0;j<limit;++j){
            const auto *q=records.data()+stride*j;
            valid+=one(pq,q,q+32,q+(pq?80:64));
        }
        NEED(valid==limit);
    };
    if(!plain) sigloop(8);
    const bool paired=action=="run"||audit;
    if(paired && direct_first) direct.run([&]{sigloop(n);});
    bool added=false,ok=false;
    NEED(!block->fChecked && !block->m_checked_merkle_root && !block->m_checked_witness_commitment && count==0);
    profile=Profile{};profile.last=now(CLOCK_MONOTONIC);
    total.run([&]{ok=chain.ProcessNewBlock(block,true,true,&added);});
    profile.change(REST);
    if(!ok || !added || count!=(plain?0:n)) {
        std::cerr<<"ProcessNewBlock="<<ok<<" new="<<added<<" verifier_calls="<<count<<"\n";
        LogInstance().m_print_to_console=true;
        NEED(LogInstance().StartLogging());
    }
    NEED(ok && added && count==(plain?0:n));
    NEED(block->fChecked && block->m_checked_merkle_root && block->m_checked_witness_commitment);
    if(paired && !direct_first) direct.run([&]{sigloop(n);});
    NEED(sched_getcpu()==cpu);
    {
        LOCK(chain.GetMutex());
        auto* tip=chain.ActiveChain().Tip();
        NEED(tip->nHeight==201 && tip->GetBlockHash()==block->GetHash() && tip->IsValid(BLOCK_VALID_SCRIPTS));
        auto& coins=chain.ActiveChainstate().CoinsTip();
        for(size_t j=1;j<=n;++j) {
            const auto& tx=*block->vtx[j];
            NEED(!coins.HaveCoin(tx.vin[0].prevout));
            for(uint32_t i=0;i<2;++i) NEED(coins.AccessCoin(COutPoint{tx.GetHash(),i}).out==tx.vout[i]);
        }
        for (const auto& c:chain.m_chainstates) if(c->CanFlushToDisk()) {c->ForceFlushStateToDisk();c->ResetCoinsViews();}
    }
    if(!plain)release_ctx(const_cast<Sec*>(ctx));
    if(action=="profile") NEED(profile.calls[SIG]==n && profile.calls[HASH]==2*n && profile.calls[SCRIPT]==n && profile.calls[replay::COIN]==3*n+1);
    std::cout<<name<<","<<mode<<","<<path<<","<<cpu<<","<<n<<","<<weight<<","<<block->GetHash().ToString()<<","<<count<<","<<direct_first;
    if(action=="run"||action=="profile"){
        std::cout<<","<<total.wall<<","<<total.cpu<<","<<total.thread<<","<<direct.wall<<","<<direct.cpu<<","<<direct.thread;
        for(int b=1;b<NUM_BUCKETS;++b)std::cout<<","<<profile.ns[b]<<","<<profile.calls[b];
    }
    std::cout<<std::endl;return 0;
} catch(const std::exception& e) { std::cerr<<e.what()<<std::endl;return 1; }
