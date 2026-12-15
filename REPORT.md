# How long does a full block of stateless SHRINCS spends take?

**15 December 2026 · Serial regtest replay with the published v.1.1 verifier**

**623 stateless payments fit.** The median for checking their signatures alone was **82.26 ms with SHA-NI** and **272.98 ms with portable SHA-256**. The corresponding median wall times for accepting the entire block were **94.96 ms** and **309.31 ms**. This supports the [rough signature-only estimate in the Delving exchange](https://delvingbitcoin.org/t/empirical-block-space-latency-benchmarks-for-post-quantum-signatures-under-bip-360-depth-1-p2mr-reproducible-offline-rust-cli/3446/19). It also answers [Jonathan’s question](https://delvingbitcoin.org/t/empirical-block-space-latency-benchmarks-for-post-quantum-signatures-under-bip-360-depth-1-p2mr-reproducible-offline-rust-cli/3446/18) for this particular valid workload. Signature verification dominated on both backends. A median or p95 from these replays cannot bound worst-case validation.

## Measured times

All figures are milliseconds per block or per block’s full set of signatures. The first three timing columns give **median / p95**. The signature column is a separate native loop over the actual block signatures and prepared digests. The last two columns are direct observations of the whole kernel call, including in-script verification. No separate measurements have been added to the observed totals.

| SHA-256 | Payments | Signature CPU | Block CPU | Block wall | Block wall middle 50% |
|---|---|---:|---:|---:|---:|
| SHA-NI | 623 stateless | 82.26 / 129.81 | 94.79 / 157.72 | 94.96 / 157.74 | 91.15–102.01 |
| SHA-NI | 623 Schnorr | 28.50 / 53.93 | 33.98 / 62.11 | 33.98 / 62.12 | 31.77–38.25 |
| SHA-NI | 5,829 Schnorr | 262.54 / 372.99 | 316.40 / 482.33 | 316.50 / 485.54 | 306.84–337.23 |
| Portable | 623 stateless | 272.98 / 445.31 | 308.20 / 480.97 | 309.31 / 480.96 | 298.38–330.46 |
| Portable | 623 Schnorr | 28.30 / 50.68 | 37.61 / 69.12 | 37.78 / 69.13 | 34.88–40.73 |
| Portable | 5,829 Schnorr | 266.87 / 421.78 | 357.04 / 644.45 | 358.63 / 645.06 | 341.15–382.79 |

**Holding the coins and payment count fixed**, the median within-group wall ratio of stateless to Schnorr was **2.83×** with SHA-NI and **8.29×** portable. Direct signature CPU ratios were 2.90× and 9.68×. The equal-count Schnorr loop had a median of about 46 µs per verification including key parsing, compared with 132 µs and 438 µs for stateless.

**Filling both blocks** changes the comparison. The Schnorr block fits 9.36 times as many payments. The stateless block took **0.30×** the paired full Schnorr wall time with SHA-NI and **0.85×** portable. Stateless was faster in 108/108 and 100/108 pairs, respectively. On portable SHA-256, total direct signature CPU across a full block was similar at a paired ratio of 1.03×. Checking the extra Schnorr transactions mattered.

Ratios use the median of per-group ratios. A ratio of the displayed medians can differ. Late trials were slower on this shared host. For example, the first and last groups of 18 portable stateless runs had median block wall times of 314.1 ms and 360.9 ms. The spread and tail estimates reflect that host variability as well as the software.

## Where validation time went

**The verifier accounted for about 87% of stateless block wall time with SHA-NI and 90% with portable SHA-256.** For these warm inputs, signature work dominated. The largest other measured component was the remaining script path, including hashing signatures for cache lookup. The profile did not isolate that individual operation.

| SHA-256 | Payments | Verifier | Sighash | Remaining script | Coin and input work | Other |
|---|---|---:|---:|---:|---:|---:|
| SHA-NI | 623 stateless | 86.93% | 0.72% | 5.39% | 1.49% | 4.88% |
| SHA-NI | 623 Schnorr | 84.35% | 1.92% | 4.06% | 2.72% | 5.96% |
| SHA-NI | 5,829 Schnorr | 82.22% | 2.30% | 4.52% | 5.20% | 5.50% |
| Portable | 623 stateless | 90.29% | 0.65% | 6.32% | 0.74% | 1.98% |
| Portable | 623 Schnorr | 77.84% | 5.02% | 6.63% | 2.75% | 7.22% |
| Portable | 5,829 Schnorr | 75.28% | 5.38% | 6.89% | 4.83% | 6.73% |

These are **median shares within separate instrumented trials**. They use each trial's own wall time as the denominator. A nested clock assigns each interval exactly once. The medians need not sum to 100%. These profiling runs were slower than the primary run. Their absolute times in `breakdown.csv` should be interpreted within that series only.

- **Verifier** covers the final native call, type and length guards and the call counter.
- **Sighash** covers transaction precomputation plus the final tagged signature hash. There were two timed regions per spend.
- **Remaining script** covers the rest of `CheckInputScripts`, including witness execution, control paths and cache operations after removing nested measurements.
- **Coin and input work** covers input value and maturity checks, relative locks, spent-output retrieval, the prototype’s tripwire lookup in the transaction loop and coin updates. It includes related bookkeeping. It is broader than a UTXO lookup alone.
- **Other** is each profile run’s residual. This includes commitments, contextual checks, remaining validation, storage and activation. No per-transaction clocks ran in the primary measurements.

The 648 main block observations made **1,528,200** successful in-kernel verifier calls. The 108 profiling observations made **254,700** more. The standalone loop and warm-ups are excluded from those counts. Across the three transaction sets the median stateless block wall times ranged from 92.76 to 96.40 ms with SHA-NI and 304.32 to 311.61 ms portable.

## What was actually validated

This test used the executable [SHRINCSnet research branch](https://github.com/shrincsnet/bitcoin-dev/tree/52785a92f5cbfa7af4be66354b151d7717b0b38f), commit `52785a92f5cbfa7af4be66354b151d7717b0b38f`. Its merge base is [Bitcoin Core v32.1](https://github.com/bitcoin/bitcoin/tree/f0de87f040621468b956f01f526a43a010310501), `f0de87f040621468b956f01f526a43a010310501`, 25 commits behind the prototype. This is a regtest experiment. Stock Core has no such active SHRINCS rule. The fork implements its own typed P2MR rules, with HashCover for the tapscript control. Its choices do not assign a CHECKSIGMUX scheme on Bitcoin.

The primary executable links that kernel with a narrow test adapter at the two final verification calls. Both arms use the **published [v.1.1 baseline](https://github.com/bruce-104/shrincs-p2mr-benchmark/releases/tag/v.1.1)**, tag commit `4e2e81034aaaf4aa2a1ee89b1e1b93e8e9a90304`. The source was in the release ZIP, whose SHA-256 is `3df560dbf318e139c4338c34a4183f1569717e997187281970313ef0cef69808`. Its C verifier targets SHRINCS reference `aba7b302fbd97059a52f06c3feb2acde9d3f56e0`. The prototype’s own verifier targets draft 0.2.0 at `4a01ad55578d83931ffa4b29f6a8931691725a12`. The unmodified prototype accepted the same blocks in a separate correctness pass. The timed numbers apply to the adapter build. No later two-way or four-way verifier was timed.

The matching Schnorr call includes x-only key parsing and uses the published libsecp256k1 revision `6e2c8bc4ecdc6e71dbe7a368f360d8d453ce435d`. Both primitives explicitly use the same v32.1 compression callback per mode. The release's availability probe and an SHA-256 known-answer check succeeded for both modes. The kernel independently reported `x86_shani(1way;2way)` or `standard` and passed its implementation self-test. Portable applies to SHA-256 compression. The rest of the binary, including curve arithmetic, used the same build in both modes.

### Blocks, inputs and control paths

A common 200-block synthetic regtest history starts at the regular regtest genesis. P2MR and HashCover activate locally at height 1. The first 100 coinbases fund 60 outputs each. The target at height 201 spends mature coins. All comparisons start at the same height-200 tip. This is a deliberately regular, warm UTXO layout. Eight disposable key pairs are reused for each scheme. No stateful signatures are present.

Each previous output commits to exactly two leaves. A single 33-byte control block supplies the sibling for either leaf. Both payments have one input, two 34-byte P2MR output scripts, a 137-byte stripped transaction, an explicit `SIGHASH_ALL` byte, a 32-byte signed digest and no annex. On the same coin the signed digests differ as required by the leaf hash and key version. The equal-count blocks have identical non-witness payment bytes. Their 623 outpoints are also the first 623 in the full Schnorr block.

| Path | Leaf / key version | Raw signature | Witness signature item | Script | Payment weight | Payments | Block bytes | Block WU |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Stateless | 0xc2 / 0x01 | 5,777 B | 5,778 B | 51 B | 6,418 | 623 | 3,742,624 | 3,999,358 |
| Schnorr, same coins | 0xc0 / 0x00 | 64 B | 65 B | 34 B | 686 | 623 | 171,588 | 428,322 |
| Schnorr, full | 0xc0 / 0x00 | 64 B | 65 B | 34 B | 686 | 5,829 | 1,603,238 | 3,999,638 |

Block weight is three times stripped bytes plus total serialized bytes. Each block includes 944 WU for the header, transaction count and coinbase with witness commitment. The counts above exclude the coinbase. The remaining 642 and 362 WU in the two full blocks cannot fit another corresponding payment. The two schemes each use a single key push and `OP_CHECKSIG`. The stateless push includes the prototype's 0x01 type plus a 48-byte key. A setup check caught the missing hash-type byte in the initial model before the verifier ran. That surfaced the prototype's required explicit hash type. Both arms were regenerated and signed with 0x01. Only valid, accepted blocks entered the benchmark.

### Measurement boundary

- The timed entry point is [`ChainstateManager::ProcessNewBlock`](https://github.com/shrincsnet/bitcoin-dev/blob/52785a92f5cbfa7af4be66354b151d7717b0b38f/src/validation.cpp#L4483) through block acceptance, best-chain activation and `ConnectBlock`. It includes proof and commitment checks, block storage, contextual checks, script execution, signature verification and UTXO changes. Block decoding and initial transaction ID calculation, setup, funding, per-trial preloading, the separate verifier loop, postconditions and final teardown flush are outside this timer.
- Each observation starts a new process, creates new in-memory index and coin databases, connects the history, warms the target coins and decodes a fresh block. Block and undo files use a private temporary directory on tmpfs. The block's validation flags are clear before the call. The script and signature caches are fresh, and assume-valid is zero. There are no worker or prefetch threads. The code requires a new block, the expected script-valid active tip, spent inputs and correct outputs. The direct loop never seeds a kernel validation cache.
- The three synthetic transaction sets differ in output amounts. Each of 108 groups contains all three arms on both backends, using one set per group. Each set appears in 36 groups. Order is balanced across six positions and shuffled with a fixed seed. The standalone verifier loop runs first in half of the groups. Every trial includes eight untimed direct warm-ups. The measurements cover variability over repeated fresh replays of three sets, not 108 unique block populations.
- The primary timers use monotonic wall and process CPU clocks. Thread CPU is retained separately. Each p95 is the sixth-highest observation out of 108 for its cell. All completed primary samples were retained. The shorter profiling series has 18 observations per cell. It is used for attribution only.
- The shared Intel Xeon Platinum 8573C cloud host ran GCC/G++ 14.2 at `-O3` on logical CPU 4 under the shared advisory benchmark lock. CPU pinning and the lock cannot reserve the physical core. No node networking, mempool, cold persistent database, production thread pool, network propagation or wallet workflow was measured. These valid workloads cannot establish a maximum, a safety bound or production latency.

### Checks and reproducibility

Each of nine target blocks passed in both modes through both the v.1.1 adapter and the original prototype, for 36 preflight acceptances. The adapter compared each incoming digest, public key and signature with the prepared data. A separate Python wire replay checked root paths, fees, paired non-witness bytes, block and witness commitments and all 1,869 stateless signatures against the published reference. Every measured adapted call had to reach the verifier exactly once per payment and succeed.

The archive includes signed synthetic blocks, the harness, diagnostic scopes, raw observations, hashes and the analysis script. See INPUTS.md for the exact separately downloaded dependencies. Run `bash replay.sh analysis` for the tables, `bash replay.sh checks` for the native acceptance checks, or `bash replay.sh measure` for a fresh measurement. Use a new extraction for a build. The accompanying README documents dependencies and the raw schema.
