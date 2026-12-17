# SHRINCS and P2MR research

This page links the draft specifications, public experiments and independent review. The measurements are from synthetic fixtures and research builds, not mainnet performance or deployment claims.

## Draft specifications

- [BIP 360: Pay-to-Merkle-Root](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki) proposes the P2MR output format. It is separate from SHRINCS.
- [BIP 363: SHRINCS](https://github.com/bitcoin/bips/pull/2407) proposes the signature scheme. The [SHRINCS staging repository](https://github.com/SHRINCS/shrincs-bip) holds the draft and Python reference implementation.

## Published measurements

| Replay | What it establishes |
| --- | --- |
| [Depth-one P2MR native verifier](https://github.com/bruce-104/shrincs-p2mr-benchmark/releases/tag/v.1.1) | Native verifier CPU time on prepared digests. The P2MR transaction weights are modelled separately. |
| [Serial full-block replay](REPORT.md) | Synthetic full-block validation in a regtest research build, with separate signature and total validation timings. |
| [Paired second-host replay](https://github.com/bruce-104/shrincs-full-block-benchmark-replay/tree/26aaa432d99645eb92dc4e2b33810a75b26fb0262e2d6795456ff40da5933d84/hetzner-paired-replay) | Recorded parallel validation on an AMD guest with SHA-NI, comparing old and updated dispatch on matched blocks. The all-Schnorr control is separate. The replay rebuilds the tables, not the timings. |

## Exploratory work and independent review

- [Jade Plus experiments](https://github.com/bruce-104/shrincs-jade-benchmarks) contain firmware build evidence and host-side equivalence checks. They do not contain measurements from a physical device.
- [Delving Bitcoin benchmark discussion](https://delvingbitcoin.org/t/empirical-block-space-latency-benchmarks-for-post-quantum-signatures-under-bip-360-depth-1-p2mr-reproducible-offline-rust-cli/3446) records assumptions, comparisons and independent reruns.
- [SHRINCS Review](https://shrincs.review/board/) is an independent community review project.

## Open questions

- Does the four-worker all-Schnorr p95 difference recur under a controlled identical-build rerun?
- Can a second native wallet recover the same P2MR outputs from the same policy backup?
