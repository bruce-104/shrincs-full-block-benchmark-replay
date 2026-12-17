# Measurement provenance

The original workload used the CPU-only research fork on regtest, with native verification and 200 history blocks. This directory is a data extract. Executable hashes identify the measured builds. They are insufficient to reconstruct unpublished builds or verify the original measurements from scratch.

## Original source revisions

| Component | Revision |
|---|---|
| shrincsnet/bitcoin-dev | `52785a92f5cbfa7af4be66354b151d7717b0b38f` |
| Bitcoin Core v32.1 base | `f0de87f040621468b956f01f526a43a010310501` |
| bruce-104/shrincs-p2mr-benchmark v.1.1 | `4e2e81034aaaf4aa2a1ee89b1e1b93e8e9a90304` |
| SHRINCS/shrincs-bip fixture reference | `aba7b302fbd97059a52f06c3feb2acde9d3f56e0` |
| SHRINCS draft cited by the fork | `4a01ad55578d83931ffa4b29f6a8931691725a12` |
| bitcoin-core/secp256k1 | `6e2c8bc4ecdc6e71dbe7a368f360d8d453ce435d` |

The original build manifest records GCC/G++ 14.2.0 on Linux x86-64. The benchmark used a research verifier hook and synthetic signed inputs. No upstream consensus support is implied.

## SHA-256 identifiers

| Original artifact | Digest |
|---|---|
| v.1.1 release archive | `3df560dbf318e139c4338c34a4183f1569717e997187281970313ef0cef69808` |
| Research kernel source archive | `259ee4bb8fc962e56e1cec31246092601672bd77b25005708136d8d8dea48808` |
| Lanes patch from the original manifest | `ef88e2bfeb9b000318f3de90795b8f54b915b3ba176d3851b64ef76681f99591` |
| Dispatch patch | `445d54b001c42914370a7843e4c7950685301491e9067d4d756e79dd881b6ea9` |
| Original lanes | `527bb3cc06e4b1a420840e7b33afe0d8a551a558462d8c3f596ee696e125138a` |
| MIX driver | `80442ef2e233f862ffe8233624d712b1c7833d7bbf00d28f560c2ba639df8862` |
| AUTO driver | `c225a2195efad3b115a8e6c82fff9445ac23d363196a412f5e47d9922a530748` |
| Patched lanes | `bd2d1ce3bf7c072a26f09da8720e20acece9832210594e6023db78986d9b3b31` |
| Signed fixture index | `efb6aa7252095cddd3586af69ba5dfcb29f2d148ce4c9dc6719a89f8cf270df8` |
| Regtest history | `7155be050211f91b6c87c0655c00e9fee6896833dc30c2a5788171100d180981` |
| mix rows | `53e50d94ca138a4fd69e73223b934bb5ee86b69339ca08ffcca1f897576f7d75` |
| auto rows | `805db3702d318b46b89383ab34087ce934454cc228bcae6c7ad1becc05157f5a` |

## Scope of the extract

The source archive checksum and all 66 member hashes listed in its checksum index were checked before extraction.

The 1,464 observations comprise 384 AUTO samples and 1,080 MIX samples. The source CSV hashes identify the full original measurement files before selection. SHA256SUMS covers the smaller extract.

AUTO includes the two SHA-NI public-wrapper routes before and after the dispatch patch for all four 623-input mixes and both worker counts. The third explicit-selection route is omitted. MIX keeps A, C, B and R on 62/561 as well as A and B on 0/623. The two phases used different drivers on the same guest. The separate stock-to-lanes comparison does not enter these figures.

Both sessions reported 32 available logical CPUs and a hypervisor. The selected guest CPUs were 0, 2, 4, 6, 8, 10, 12, 14 and 16. The caller used 8, leaving a common eight-CPU pool to workers. This reports guest placement only. Every selected row used memory layout 2, with history and direct-verification buffers released before the measured call.

Extraction checked the original row and fixture hashes, expected SHA backend, thread counts, peak reset, signed block identity, weight, per-scheme verification counts and lane totals. Offline replay checks grouping, units and pairing against the reduced data. It does not independently inspect the omitted call logs, original binaries or block bytes.

## Distribution

The accompanying original reanalysis script and documentation use the repository's [MIT license](LICENSE). The numeric measurements and fixture identifiers come from synthetic regtest experiments. No implementation code from Bitcoin Core, libsecp256k1, SHRINCS or the original benchmark drivers is bundled. Those projects retain their own licenses.
