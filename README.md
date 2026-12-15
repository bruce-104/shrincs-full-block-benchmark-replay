# SHRINCS full-block benchmark: serial regtest replay

`REPORT.md` gives the findings. This is a regtest research test with generated coins. It runs the kernel in the test process. There is no node, network, wallet, external service, GPU, worker pool or production key. Do not use the public fixture keys for value.

## Rebuild the recorded comparison

Run the following from inside a fresh extraction of `shrincs-block-replay`. Analysis uses Python 3.12, Bash, GNU coreutils and no Python packages. Leave Python assertions on.

```bash
bash replay.sh analysis
```

This checks all input hashes and recreates the four CSV tables under `work/recomputed`. Each table must byte-match the recorded table. The raw timing units are nanoseconds. The summary tables use milliseconds.

## Compile and validate the blocks

Use Linux x86-64 with SHA-NI, SSSE3 and SSE4.1. The measured tools were GCC/G++ 14.2, CMake 4.5.1, Ninja, GNU binutils, Git for local file hashes, tar, gzip, Python 3.12 and Debian 13. Place the exact source archives and Debian amd64 Boost 1.83 header package in `input/` first. The download links and expected SHA-256 hashes are in `INPUTS.md`. Offline validation needs those files already present; analysis needs no downloads. `dpkg-deb` is used for local extraction only. There is no system installation. Allow several GiB for temporary compilation. A new extraction is needed for each build command.

```bash
bash replay.sh checks
```

This rebuilds the published comparator, reconstructs all digest records from the wire blocks, checks the Python reference, compiles libbitcoinkernel and validates all nine blocks on both paths under both kernel SHA modes. The kernel build disables the wallet, daemon, IPC and command line interface. The test executable has no P2P support. The unmodified executable links directly to the original library. Its hook count is zero because no test hooks are installed. For the adapted build an empty hook count fails the test. Every record has to match the generated digest, public key and signature byte for byte in the audit pass.

## Collect a new timing sample

Start from another clean extraction. This single command includes the checks above.

```bash
bash replay.sh measure
```

Set `CPU` to a logical CPU in the caller's affinity mask if desired. The default is the middle allowed CPU. Set `JOBS` to limit kernel compilation. The selected CPU runs all timed observations in sequence. During each measurement campaign the Python controller acquires the nonblocking exclusive advisory lock `/tmp/bitcoin-overnight-benchmark.lock`. On contention the measurement exits without claiming a result. Successful results appear in `work/fresh/`. The original records under `raw/` remain intact.

Each observation gets a new process and exclusive ephemeral regtest directory under `/tmp`. The process loads the 200-block history through the same kernel, reads the inputs into the coins cache and checks that the candidate has no validation flags set. The candidate starts from the same height-200 tip. It is decoded once, outside timing. The entry point is `ChainstateManager::ProcessNewBlock`. The caller verifies the header proof before declaring minimum work checked. Core independently calls `CheckBlock`. The test requires active P2MR, tapscript, the exact new tip, script-valid status, the expected number of real verifier calls on adapted runs, all input coins spent and all output values and scripts present. A true return from the entry point alone is insufficient.

`work/block` uses the published v.1.1 shared object for both arms. Its only live interpreter changes are final verifier calls under fixed input-length guards. The profiling macro compiles to a no-op in this binary. The matching secp256k1 call parses the x-only key on every verification. The normal script and signature cache logic stays in place. There are no previous results for these payments in a fresh process. For every arm there are eight untimed direct warm-up calls. Timed direct verification reads the same prepared 32-byte digests, raw public keys and signatures from a contiguous array in a separate loop. The independently timed block path builds its own sighashes.

`work/profile` recompiles the interpreter and validation objects with nested monotonic stopwatch scopes. This executable runs a separate shorter experiment. It measures mutually exclusive wall intervals per observation. `source/build_driver.py` specifies the complete changes as exact single-match substitutions on temporary source copies. There are no changes to the kernel source tree. No instrumented sub-timers run in the primary block measurements.

## Files

- `provenance.json` names the public revisions, assets, digests and Delving posts. Third-party dependencies are not redistributed in this ZIP. Use the exact assets listed in `INPUTS.md`, not their latest versions. The v.1.1 tag checkout alone does not contain the native code.
- `fixtures/history.bin` has 200 length-prefixed regtest blocks. Each length is four little-endian bytes. Each of the other nine files is one complete wire block. The number in the filename selects the synthetic transaction set.
- `source/check_wire.py` checks PoW, transaction and witness commitments, sibling paths, fees, signatures and identical underlying spends. The same three matched sets of 623 Schnorr transactions also appear at the beginning of the full Schnorr blocks.
- `raw/blocks.json` gives block hashes, byte lengths, weights and digest-record hashes. `raw/checks.csv` contains the acceptance log. `raw/run.csv` and `raw/profile.csv` give one row per observation, with the corresponding JSON file recording the lock, device capabilities, CPU affinity and binary digests. The standalone raw CSV combines the two files with a phase column.
- In the data, `sl` denotes a full stateless block, `equal` the equal-input Schnorr block and `full` the full Schnorr block. Mode 1 is portable SHA-256, mode 2 is SHA-NI. The `block_cpu` and `sig_cpu` fields measure process CPU. The `thread` columns track the calling thread. Component zeros on main runs and direct-loop zeros on profile runs denote inactive timers. The calculated residual is the total wall duration minus that same trial's scoped wall intervals.
- `raw/summary.csv`, `paired.csv`, `strata.csv` and `breakdown.csv` give distributions, within-group ratios and differences, sensitivity to fixture and order, and the disjoint timing breakdown. The median uses the mean of the middle pair for even sample sizes. Percentiles use nearest ranks.
