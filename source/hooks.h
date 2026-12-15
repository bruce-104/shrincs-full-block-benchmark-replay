// Valid, synthetic 1-in-2-out P2MR fixture hook only. No consensus deployment.
#pragma once
#include <array>
#include <cstdint>
#include <span>
#include <time.h>
#include <cstdlib>
namespace replay {
using Bytes = std::span<const unsigned char>;
bool verify(bool stateless, Bytes msg, Bytes pub, Bytes sig);
enum Bucket { REST, SIG, HASH, SCRIPT, COIN, NUM_BUCKETS };
using u64 = uint64_t;
inline u64 now(clockid_t cid) {
    timespec t;
    if (clock_gettime(cid,&t)) std::abort();
    return u64(t.tv_sec)*1000000000ULL + t.tv_nsec;
}
struct Profile {
    std::array<u64, NUM_BUCKETS> ns{},calls{};
    Bucket current=REST;
    u64 last=0;
    void change(Bucket b) {
        const auto t=now(CLOCK_MONOTONIC);
        ns[current]+=t-last;
        last=t; current=b;
    }
};
inline Profile profile;
struct Scope {
    const Bucket old;
    explicit Scope(Bucket b):old(profile.current) {profile.change(b); ++profile.calls[b];}
    ~Scope(){profile.change(old);}
};
}
#if defined(PROFILE_BLOCK)
#define RB_SCOPE(name, bucket) replay::Scope name(replay::bucket)
#else
#define RB_SCOPE(name, bucket) ((void)0)
#endif
